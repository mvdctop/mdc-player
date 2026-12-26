"""Convert PGS display sets extracted from MKV to positioned, transparent PNGs without decoding video."""

from dataclasses import dataclass
from io import BytesIO
from struct import Struct
from threading import Event

from PIL import Image

# Read the SUP stream one segment at a time and cap total input and cached PNG bytes separately.
MAX_SUP_BYTES = 128 * 1024 * 1024
MAX_PNG_BYTES = 64 * 1024 * 1024
MAX_FRAMES = 20_000
MAX_PIXELS = 4096 * 2160
MAX_RLE_BYTES = 2 * MAX_PIXELS + 8192
HEADER = Struct('>2sIIBH')
U16 = Struct('>H')
PAIR = Struct('>HH')
RECT = Struct('>HHHH')
CLOCK_WRAP = 1 << 32


@dataclass
class PGSTrack:
    # Each display set replaces the previous frame. An empty layer list clears the screen.
    frames: list[tuple[float, int, int, list[tuple[int, int, int, int, int]]]]
    images: list[bytes]


@dataclass
class _Object:
    version: int
    width: int
    height: int
    length: int
    rle: bytearray
    complete: bool = False


def _require(ok):
    if not ok:
        raise ValueError('Invalid or oversized PGS data')


def _size(w, h):
    _require(0 < w <= 4096 and 0 < h <= 2160 and w * h <= MAX_PIXELS)


def _pixels(obj, cancel):
    width, height, data = obj.width, obj.height, obj.rle
    image = bytearray(width * height)
    i = x = y = 0
    while i < len(data):
        if not x and cancel is not None and cancel.is_set():
            raise ValueError('PGS decoding cancelled')
        _require(y < height)
        color = data[i]
        i += 1
        length = 1
        if not color:
            _require(i < len(data))
            flags = data[i]
            i += 1
            if not flags:
                x, y = 0, y + 1
                continue
            length = flags & 0x3F
            if flags & 0x40:
                _require(i < len(data))
                length = (length << 8) | data[i]
                i += 1
            if flags & 0x80:
                _require(i < len(data))
                color = data[i]
                i += 1
        _require(0 < length <= width - x)
        start = y * width + x
        image[start:start + length] = bytes((color,)) * length
        x += length
    _require(y == height or (y == height - 1 and x == width))
    return Image.frombytes('P', (width, height), bytes(image))


def _rgba(y, cr, cb, alpha, hd):
    luma = (y - 16) * (255 / 219)
    cr, cb = (cr - 128) * (255 / 224), (cb - 128) * (255 / 224)
    kr, kb = (0.2126, 0.0722) if hd else (0.299, 0.114)
    red, blue = 2 * (1 - kr) * cr, 2 * (1 - kb) * cb
    green = -(kr * red + kb * blue) / (1 - kr - kb)
    return bytes([*(max(0, min(255, round(luma + v))) for v in (red, green, blue)), alpha])


def decode_sup(data: bytes, *, cancel: Event | None = None) -> PGSTrack:
    return decode_sup_stream(BytesIO(data), cancel=cancel)


def decode_sup_stream(stream, *, cancel: Event | None = None, on_frame=None) -> PGSTrack:
    palettes, objects, windows = {}, {}, {}
    frames, images, image_ids = [], [], {}
    png_bytes = pixel_work = 0
    pos = 0
    presentation = None
    last_pts = None
    while header := stream.read(HEADER.size):
        if cancel is not None and cancel.is_set():
            raise ValueError('PGS decoding cancelled')
        _require(len(header) == HEADER.size)
        magic, pts, _, kind, length = HEADER.unpack(header)
        pos += HEADER.size + length
        _require(magic == b'PG' and pos <= MAX_SUP_BYTES)
        segment = stream.read(length)
        _require(len(segment) == length)
        if kind == 0x16:  # PCS
            _require(presentation is None and length >= 11 and segment[10] <= 16)
            width, height = PAIR.unpack_from(segment)
            _size(width, height)
            if segment[7] & 0x80:  # Epoch Start
                palettes.clear()
                objects.clear()
                windows.clear()
            offset, refs = 11, []
            for _ in range(segment[10]):
                _require(offset + 8 <= length)
                obj_id = U16.unpack_from(segment, offset)[0]
                window_id, flags = segment[offset + 2:offset + 4]
                x, y = PAIR.unpack_from(segment, offset + 4)
                offset += 8
                crop = None
                if flags & 0x80:
                    _require(offset + 8 <= length)
                    crop = RECT.unpack_from(segment, offset)
                    offset += 8
                refs.append((obj_id, window_id, x, y, crop))
            _require(offset == length)
            # Unwrap the 32-bit SUP clock at 90 kHz against the previous display set.
            # A first timestamp just before rollover represents a cue just before the video start after rebasing.
            anchor = last_pts if last_pts is not None else CLOCK_WRAP // 2 - 90_000 * 60
            pts = anchor + (pts - anchor + CLOCK_WRAP // 2) % CLOCK_WRAP - CLOCK_WRAP // 2
            last_pts = pts
            presentation = pts / 90_000, width, height, segment[9], refs
        elif kind == 0x17:  # WDS
            _require(length >= 1 and length == 1 + segment[0] * 9)
            windows = {segment[i]: RECT.unpack_from(segment, i + 1) for i in range(1, length, 9)}
        elif kind == 0x14:  # PDS may update only part of the palette.
            _require(length >= 2 and (length - 2) % 5 == 0)
            palette = palettes.setdefault(segment[0], {})
            for i in range(2, length, 5):
                palette[segment[i]] = tuple(segment[i + 1:i + 5])
        elif kind == 0x15:  # ODS
            _require(length >= 4)
            obj_id = U16.unpack_from(segment)[0]
            version, flags = segment[2:4]
            offset = 4
            if flags & 0x80:
                _require(length >= 11 and (obj_id in objects or len(objects) < 256))
                size = int.from_bytes(segment[4:7], 'big') - 4
                w, h = PAIR.unpack_from(segment, 7)
                _size(w, h)
                _require(0 < size <= MAX_RLE_BYTES)
                objects[obj_id] = _Object(version, w, h, size, bytearray())
                offset = 11
            obj = objects.get(obj_id)
            _require(obj is not None and obj.version == version and not obj.complete)
            _require(len(obj.rle) + length - offset <= obj.length)
            obj.rle.extend(segment[offset:])
            if flags & 0x40:
                _require(len(obj.rle) == obj.length)
                obj.complete = True
        elif kind == 0x80:  # END
            _require(length == 0 and presentation is not None and len(frames) < MAX_FRAMES)
            start, width, height, palette_id, refs = presentation
            layers = []
            palette = palettes.get(palette_id)
            if refs:
                _require(palette is not None)
                rgba = bytearray(1024)
                for color, values in palette.items():
                    rgba[4 * color:4 * color + 4] = _rgba(*values, height > 576)
            for obj_id, window_id, x, y, crop in refs:
                obj = objects.get(obj_id)
                _require(obj is not None and obj.complete)
                cx, cy, w, h = crop if crop is not None else (0, 0, obj.width, obj.height)
                _require(w and h and cx + w <= obj.width and cy + h <= obj.height)
                wx, wy, ww, wh = windows.get(window_id, (0, 0, width, height))
                left, top = max(x, wx), max(y, wy)
                right, bottom = min(x + w, wx + ww, width), min(y + h, wy + wh, height)
                if left >= right or top >= bottom:
                    continue
                pixel_work += obj.width * obj.height
                _require(pixel_work <= 2_000_000_000)
                image = _pixels(obj, cancel).crop((cx + left - x, cy + top - y, cx + right - x, cy + bottom - y))
                image.putpalette(bytes(rgba), rawmode='RGBA')
                box = image.convert('RGBA').getchannel('A').getbbox()
                if box is None:
                    continue
                output = BytesIO()
                # Keep the PGS palette and per-color alpha to avoid storing full RGBA images in the cache.
                image.crop(box).save(output, 'PNG', compress_level=6)
                png = output.getvalue()
                if png not in image_ids:
                    png_bytes += len(png)
                    _require(png_bytes <= MAX_PNG_BYTES)
                    image_ids[png] = len(images)
                    images.append(png)
                layers.append((image_ids[png], left + box[0], top + box[1], box[2] - box[0], box[3] - box[1]))
            frame = (start, width, height, layers)
            frames.append(frame)
            if on_frame is not None:
                on_frame(frame, images)
            presentation = None
        else:
            raise ValueError('Unknown PGS segment')
    _require(presentation is None and bool(images))
    frames.sort(key=lambda frame: frame[0])
    return PGSTrack(frames, images)
