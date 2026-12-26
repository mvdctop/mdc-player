function initialize(id, mediaPath, direct, labels, subtitleLabels, attempts = 0) {
    const root = document.getElementById(id);
    const video = root?.querySelector('video');
    let stopped = false;
    if (!video && attempts < 60) {
        requestAnimationFrame(() => initialize(id, mediaPath, direct, labels, subtitleLabels, attempts + 1));
        return;
    }
    if (!video || root.dataset.controlsReady) return;
    root.dataset.controlsReady = 'true';
    const events = new AbortController();
    const original = new URL((window.path_prefix || '') + mediaPath, document.baseURI).href;
    const listen = (target, event, handler) => target.addEventListener(event, handler, {signal: events.signal});
    const bar = document.createElement('div');
    bar.className = 'mdc-video-controls';
    root.append(bar);
    const buttons = document.createElement('div');
    buttons.className = 'mdc-video-buttons';
    bar.append(buttons);
    const iconPaths = {
        settings: 'M3 5h3V3h3v2h12v2H9v2H6V7H3zm0 6h12V9h3v2h3v2h-3v2h-3v-2H3zm0 6h5v-2h3v2h10v2H11v2H8v-2H3z',
        play_arrow: 'M8 5v14l11-7z',
        pause: 'M6 5h4v14H6zm8 0h4v14h-4z',
        volume_up: 'M3 9v6h4l5 5V4L7 9H3zm13.5 3a4.5 4.5 0 0 0-2.5-4v8a4.5 4.5 0 0 0 2.5-4zM14 3.2v2.1a7 7 0 0 1 0 13.4v2.1a9 9 0 0 0 0-17.6z',
        volume_off: 'M3 9v6h4l5 5V4L7 9H3zm12.4-.4L18 11.2l2.6-2.6L22 10l-2.6 2.6L22 15.2l-1.4 1.4-2.6-2.6-2.6 2.6-1.4-1.4 2.6-2.6L14 10z',
        fullscreen: 'M7 14H5v5h5v-2H7v-3zm-2-4h2V7h3V5H5v5zm12 7h-3v2h5v-5h-2v3zM14 5v2h3v3h2V5h-5z',
    };
    const setIcon = (element, name) => {
        if (element.dataset.icon === name) return;
        element.dataset.icon = name;
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('viewBox', '0 0 24 24');
        svg.setAttribute('width', '24');
        svg.setAttribute('height', '24');
        svg.setAttribute('fill', 'currentColor');
        svg.setAttribute('aria-hidden', 'true');
        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('d', iconPaths[name]);
        svg.append(path);
        element.replaceChildren(svg);
    };
    const button = (icon, label, action) => {
        const element = document.createElement('button');
        element.type = 'button';
        if (icon) setIcon(element, icon);
        element.setAttribute('aria-label', label);
        element.title = label;
        element.onclick = action;
        buttons.append(element);
        return element;
    };
    const toggle = () => {
        if (playAfterSeek !== null) {
            playAfterSeek = !playAfterSeek;
            update();
        } else if (video.paused) video.play().catch(() => show());
        else video.pause();
    };
    const play = button('play_arrow', labels.play, toggle);
    const time = document.createElement('span');
    time.className = 'mdc-video-time';
    time.setAttribute('aria-label', labels.elapsed);
    buttons.append(time);
    const seek = document.createElement('input');
    seek.type = 'range'; seek.min = 0; seek.max = 1000; seek.value = 0;
    seek.setAttribute('aria-label', labels.seek);
    seek.oninput = () => {
        seek.style.setProperty('--seek-progress', `${seek.value / 10}%`);
        if (!copying && duration()) jump(seek.value / 1000 * duration());
    };
    seek.className = 'mdc-video-seek';
    bar.prepend(seek);
    const mute = button('volume_up', labels.volume, () => setMuted(!isMuted()));
    const volume = document.createElement('input');
    volume.type = 'range'; volume.min = 0; volume.max = 1; volume.step = .01;
    volume.value = video.volume;
    volume.className = 'mdc-video-volume';
    volume.setAttribute('aria-label', labels.volume);
    volume.oninput = () => { video.volume = Number(volume.value); setMuted(false); };
    buttons.append(volume);
    let nativeFullscreen = false;
    const fullscreen = () => {
        if (labels.nativeWindow) {
            nativeFullscreen = !nativeFullscreen;
            root.dispatchEvent(new CustomEvent('mdcfullscreen', {detail: nativeFullscreen}));
            show();
            return;
        }
        const task = document.fullscreenElement === root ? document.exitFullscreen() : root.requestFullscreen?.();
        task?.catch(() => {});
    };
    button('fullscreen', labels.fullscreen, fullscreen);
    const episode = name => root.dispatchEvent(new CustomEvent(name));
    if (labels.previous) button(null, labels.previousEpisode, () => episode('mdcprevious')).textContent = '⏮';
    if (labels.following) button(null, labels.nextEpisode, () => episode('mdcnext')).textContent = '⏭';
    let info = {}, base = 0, copying = false, chosen = -1, tried = false;
    let pendingSeek = null, lastTime = 0, queuedJump = null, jumpTimer, locating;
    let probed = false, earlyFailure = null;
    let playAfterSeek = null;
    let seekRetry, seekTimeout, preroll;
    const isMuted = () => (preroll || video).muted;
    const setMuted = muted => {
        (preroll || video).muted = muted;
        update();
    };
    const stopPreroll = () => {
        if (!preroll) return;
        cancelAnimationFrame(preroll.frame);
        video.pause();
        video.playbackRate = preroll.playbackRate;
        video.muted = preroll.muted;
        preroll = null;
    };
    let seekSubtitleReady = () => true, prepareSeekSubtitle = () => {};
    const containsTime = (ranges, time) => {
        for (let i = 0; i < ranges.length; i++) {
            if (ranges.start(i) <= time && time <= ranges.end(i)) return true;
        }
        return false;
    };
    const seekLoading = document.createElement('div');
    seekLoading.className = 'mdc-video-seek-loading';
    seekLoading.hidden = true;
    seekLoading.setAttribute('role', 'status');
    seekLoading.setAttribute('aria-label', labels.seeking);
    video.parentElement.append(seekLoading);
    const wantsPlayback = () => playAfterSeek ?? !video.paused;
    const cancelSeek = () => {
        clearTimeout(seekRetry);
        seekRetry = undefined;
        clearTimeout(seekTimeout);
        clearTimeout(jumpTimer);
        locating?.abort();
        locating = queuedJump = pendingSeek = playAfterSeek = null;
        stopPreroll();
        seekLoading.hidden = true;
    };
    const finishSeek = () => {
        const resume = playAfterSeek;
        cancelSeek();
        if (resume && !video.error) video.play().catch(show);
        update();
    };
    const failSeek = () => {
        finishSeek();
        report(labels.failed);
        show();
    };
    const position = () => queuedJump ?? (base + (pendingSeek ?? video.currentTime));
    const duration = () => (copying ? info.duration :
        (Number.isFinite(video.duration) ? video.duration : info.duration)) || 0;
    const clamp = seconds => Math.max(0, Math.min(seconds, duration() ? Math.max(0, duration() - 0.05) : seconds));
    const menu = document.createElement('div');
    menu.className = 'mdc-playback-menu';
    menu.hidden = true;
    bar.append(menu);
    const settings = button('settings', labels.settings, () => {
        ratePopup.hidden = true;
        rateButton.setAttribute('aria-expanded', 'false');
        menu.hidden = !menu.hidden;
        settings.setAttribute('aria-expanded', String(!menu.hidden));
        show();
    });
    buttons.insertBefore(settings, settings.previousElementSibling);
    settings.setAttribute('aria-expanded', 'false');
    const rateWrap = document.createElement('span');
    rateWrap.className = 'mdc-video-rate mdc-video-rate-wrap';
    const rateButton = document.createElement('button');
    rateButton.type = 'button';
    rateButton.className = 'mdc-video-rate-button';
    rateButton.title = labels.speed;
    rateButton.setAttribute('aria-label', labels.speed);
    rateButton.setAttribute('aria-expanded', 'false');
    const rateLabel = document.createElement('span');
    rateLabel.className = 'mdc-video-rate-label';
    rateButton.append(rateLabel);
    const ratePopup = document.createElement('div');
    ratePopup.className = 'mdc-video-rate-popup';
    ratePopup.hidden = true;
    const rateSlider = document.createElement('input');
    rateSlider.type = 'range';
    rateSlider.className = 'mdc-video-rate-slider';
    rateSlider.min = '0.5';
    rateSlider.max = '3';
    rateSlider.step = '0.25';
    rateSlider.value = '1';
    rateSlider.title = labels.speed;
    rateSlider.setAttribute('aria-label', labels.speed);
    ratePopup.append(rateSlider);
    rateWrap.append(rateButton, ratePopup);
    rateButton.addEventListener('click', event => {
        event.stopPropagation();
        ratePopup.hidden = !ratePopup.hidden;
        rateButton.setAttribute('aria-expanded', String(!ratePopup.hidden));
        show();
    });
    buttons.insertBefore(rateWrap, settings);
    const playbackRate = () => (preroll || video).playbackRate;
      const updateRate = () => {
          const value = Math.round(playbackRate() * 4) / 4;
           rateLabel.textContent = value + 'x';
          rateSlider.value = String(value);
          const progress = ((value - 0.5) / (3 - 0.5)) * 100;
          rateSlider.style.setProperty('--rate-progress', progress + '%');
      };
    const setRate = speed => {
          const value = Math.max(0.5, Math.min(3, Math.round(Number(speed) * 4) / 4));
          (preroll || video).playbackRate = value;
        updateRate();
    };
      rateSlider.addEventListener('input', () => setRate(rateSlider.value));
    updateRate();
    const changeRate = amount => setRate(Math.max(0.5, Math.min(3, playbackRate() + amount)));
    const element = (tag, parent, text = '') => {
        const node = document.createElement(tag);
        node.textContent = text;
        parent.append(node);
        return node;
    };
    const field = (title, type) => {
        const row = element('label', menu, title);
        const control = element(type, row);
        control.setAttribute('aria-label', title);
        return control;
    };
    const mode = element('strong', menu, labels.stream + ' · ' + labels.direct);
    const summary = element('div', menu);
    const currentAudio = element('div', menu);
    const describeVideo = () => {
        const width = info.width || video.videoWidth;
        const height = info.height || video.videoHeight;
        const hdr = {smpte2084:'HDR PQ', 'arib-std-b67':'HDR HLG'}[info.transfer];
        const details = [info.codec?.toUpperCase(), width && height ? width + ' × ' + height : '',
            info.pixel, hdr, info.bitrate ? (info.bitrate / 1e6).toFixed(2) + ' Mb/s' : ''].filter(Boolean);
        summary.textContent = details.length ? [labels.video, ...details].join(' · ') : '';
    };
    describeVideo();
    const warning = element('div', menu);
    warning.className = 'mdc-player-warning';
    const notices = element('div', root);
    notices.className = 'mdc-video-notices';
    const message = element('span', notices);
    message.hidden = true;
    message.setAttribute('role', 'status');
    const report = text => {
        message.hidden = !text;
        message.textContent = text;
    };
    const source = field(labels.audio, 'select');
    source.parentElement.hidden = true;
    const delay = field(labels.offset, 'input');
    delay.type = 'number'; delay.min = -600; delay.max = 600; delay.step = 0.1; delay.value = 0;
    delay.parentElement.hidden = !subtitleLabels.length;
    let retime = () => {}, cycleSubtitle = () => {}, resetBitmap = () => {}, syncText = () => {};
    let switchingSource = false;
    delay.oninput = () => { if (delay.validity.valid) retime(); };
    const switchSource = (value, when, playAfter, origin = when, inputStart = when) => {
        switchingSource = true;
        syncText();
        resetBitmap();
        queuedJump = null;
        copying = value !== '';
        chosen = copying ? Number(value) : (info.audio?.find(a => a.default) || info.audio?.[0])?.index ?? -1;
        source.value = value;
        const converted = info.audio?.find(a => a.index === chosen)?.transcode;
        const stream = copying ? 'fMP4 · ' + (converted ? labels.convert : labels.remux) : labels.direct;
        mode.textContent = labels.stream + ' · ' + stream;
        base = copying ? origin : 0;
        pendingSeek = copying ? (origin < when ? when - origin : null) : when;
        video.autoplay = false;
        if (playAfterSeek !== null) video.preload = 'auto';
        video.defaultPlaybackRate = video.playbackRate;
        video.src = copying ? original + '?' + new URLSearchParams({audio: chosen, start: inputStart}) : original;
        video.load();
        report('');
        video.playbackRate = video.defaultPlaybackRate;
        if (playAfterSeek !== null) {
            prepareSeekSubtitle(when);
            if (pendingSeek !== null) startPreroll();
        } else if (playAfter) video.play().catch(show);
        retime();
        checkAudio();
        update();
    };
    const locateStream = async (value, target) => {
        const request = locating = new AbortController();
        let origin = target, inputStart = target;
        try {
            const query = new URLSearchParams({audio: value, start: target, locate: true});
            const response = await fetch(original + '?' + query, {signal: request.signal});
            if (response.ok) {
                const {position, start} = await response.json();
                if (Number.isFinite(position) && position >= 0 && position <= target) origin = position;
                if (Number.isFinite(start) && start >= 0 && start <= target) inputStart = start;
            }
        } catch {
            // If the seek probe fails, playback can still use FFmpeg's input seek.
        }
        if (locating === request && !stopped && root.isConnected) {
            locating = null;
            switchSource(value, target, playAfterSeek, origin, inputStart);
        }
    };
    const seekStream = (value, target, playAfter, reuseBuffer = false) => {
        cancelSeek();
        resetBitmap();
        const relative = target - base;
        const buffered = value !== '' && reuseBuffer && Number(value) === chosen && !switchingSource && !video.error &&
            containsTime(video.buffered, relative);
        if (buffered && containsTime(video.seekable, relative)) {
            prepareSeekSubtitle(target);
            video.currentTime = relative;
            if (playAfter && video.paused) video.play().catch(show);
            update();
            return;
        }
        const prerollBuffered = buffered && relative >= video.currentTime && relative - video.currentTime <= 2;
        playAfterSeek = playAfter;
        seekLoading.hidden = false;
        video.pause();
        seekTimeout = setTimeout(failSeek, 20000);
        if (prerollBuffered) {
            pendingSeek = relative;
            prepareSeekSubtitle(target);
            applyPendingSeek();
            if (pendingSeek !== null) startPreroll();
            else resumeAfterSeek();
        } else {
            queuedJump = target;
            jumpTimer = setTimeout(() => {
                if (stopped || !root.isConnected) return;
                if (value !== '' && target) void locateStream(value, target);
                else switchSource(value, target, wantsPlayback());
            }, 250);
        }
        syncText();
        update();
    };
    const jump = seconds => {
        const target = clamp(seconds);
        if (copying) seekStream(source.value, target, wantsPlayback(), true);
        else {
            pendingSeek = null;
            video.currentTime = target;
            update();
        }
    };
    seek.onchange = () => { if (duration()) jump(Number(seek.value) / 1000 * duration()); };
    const audioMime = {aac:'audio/mp4; codecs="mp4a.40.2"', ac3:'audio/mp4; codecs="ac-3"',
        eac3:'audio/mp4; codecs="ec-3"', opus:'audio/webm; codecs="opus"', mp3:'audio/mpeg'};
    const unsupportedAudio = codec => ['dts', 'truehd'].includes(codec) ||
        (audioMime[codec] && !video.canPlayType(audioMime[codec]));
    const checkAudio = () => {
        const track = info.audio?.find(a => a.index === chosen);
        const output = copying && track?.transcode ? ' → AAC 2.0' : '';
        currentAudio.textContent = track ? labels.audio + ' · ' + track.label + output : '';
        source.title = currentAudio.textContent;
        const codec = copying && track?.transcode ? 'aac' : track?.codec;
        const profiles = {h264:'avc1.42E01E', hevc:'hvc1.1.6.L93.B0', av1:'av01.0.05M.08', vp9:'vp09.00.10.08'};
        const profile = profiles[info.codec];
        const likelyUnsupported = (profile && !video.canPlayType(`video/mp4; codecs="${profile}"`)) ||
            unsupportedAudio(codec);
        warning.textContent = info.missing ? labels.missing : likelyUnsupported ? labels.unsupported : '';
    };
    source.onchange = () => {
        const when = video.error ? lastTime : position();
        seekStream(source.value, clamp(when), wantsPlayback() || !!video.error);
    };
    const recoverPlayback = ({code, when, resume}) => {
        cancelSeek();
        if (!copying && !tried && info.remux && [3, 4].includes(code)) {
            tried = true;
            seekStream(String(chosen), clamp(when), resume);
        } else report(info.missing ? labels.missing : labels.failed);
        show();
    };
    listen(video, 'error', () => {
        const code = video.error?.code;
        if (!code || code === 1 || stopped || !root.isConnected) return;
        // A direct error delivered while a selected remux is queued belongs to the old source.
        if (queuedJump !== null || locating) return;
        const failure = {code, when: lastTime, resume: wantsPlayback() || !video.readyState};
        if (!probed) {
            earlyFailure = failure;
            report(labels.reading);
        } else recoverPlayback(failure);
    });
    const resumeAfterSeek = () => {
        if (playAfterSeek === null || pendingSeek !== null || video.readyState < 2 ||
            video.seeking || switchingSource || queuedJump !== null || locating) return;
        if (seekSubtitleReady()) finishSeek();
        else seekRetry ??= setTimeout(finishSeek, 200);
    };
    video.addEventListener('seeked', resumeAfterSeek);
    const applyPendingSeek = () => {
        if (pendingSeek === null || !video.readyState) return;
        const target = pendingSeek;
        // Buffered fragmented MP4 can still lack seekable ranges.
        // Forcing a seek in this case can send playback back to the start.
        const canSeek = !copying || (containsTime(video.buffered, target) && containsTime(video.seekable, target));
        if (!canSeek && video.currentTime < target) return;
        pendingSeek = null;
        stopPreroll();
        if (canSeek && target !== video.currentTime) video.currentTime = target;
    };
    const tickPreroll = () => {
        applyPendingSeek();
        if (preroll) preroll.frame = requestAnimationFrame(tickPreroll);
        else resumeAfterSeek();
    };
    const startPreroll = () => {
        // Browsers may stop buffering fragmented MP4 while paused.
        // Fast-forward silently behind the overlay until playback reaches the target.
        const state = preroll = {muted: video.muted, playbackRate: video.playbackRate};
        video.muted = true;
        video.playbackRate = 4;
        state.frame = requestAnimationFrame(tickPreroll);
        video.play().catch(error => {
            if (error.name !== 'AbortError' && preroll === state) failSeek();
        });
    };
    for (const event of ['loadedmetadata', 'loadeddata', 'canplay', 'progress', 'timeupdate']) {
        video.addEventListener(event, () => {
            if (video.readyState >= 2) switchingSource = false;
            applyPendingSeek();
            resumeAfterSeek();
        });
    }
    root.addEventListener('mdcmediainfo', ({detail}) => {
        if (stopped || !root.isConnected) return;
        probed = true;
        info = detail;
        report('');
        describeVideo();
        const tracks = info.audio || [];
        const preferred = tracks.find(a => a.default) || tracks[0];
        chosen = preferred?.index ?? -1;
        if (info.remux) {
            source.add(new Option(labels.direct, ''));
            for (const track of tracks) source.add(new Option(track.label, String(track.index)));
            if (!tracks.length) source.add(new Option(labels.remux, '-1'));
            source.parentElement.hidden = false;
        }
        if (earlyFailure) recoverPlayback(earlyFailure);
        else if (info.remux && (!direct || info.repair_pts || unsupportedAudio(preferred?.codec))) {
            seekStream(String(chosen), clamp(position()), wantsPlayback() || !video.readyState);
        } else if (!direct) {
            video.src = original;
            video.play().catch(show);
            if (info.missing) report(labels.missing);
        }
        checkAudio();
        if (info.chapters?.length) {
            const chapter = field(labels.chapters, 'select');
            chapter.add(new Option(labels.chapters, ''));
            info.chapters.forEach((item, index) => {
                chapter.add(new Option(format(item.start) + ' · ' + (item.title || '#' + (index + 1)), item.start));
            });
            chapter.onchange = () => {
                if (chapter.value !== '') jump(Number(chapter.value));
                chapter.value = '';
                settings.click();
            };
        }
        update();
    }, {once: true});
    root.addEventListener('pointerdown', e => {
          if (!ratePopup.hidden && !rateWrap.contains(e.target)) {
              ratePopup.hidden = true;
              rateButton.setAttribute('aria-expanded', 'false');
          }
          if (!menu.hidden && !menu.contains(e.target) && !settings.contains(e.target)) settings.click();
    });
    video.addEventListener('resize', describeVideo, {signal: events.signal});
    let clearSubtitle = () => {};
    if (subtitleLabels.length) {
        const select = field(labels.subtitles, 'select');
        menu.insertBefore(select.parentElement, delay.parentElement);
        select.add(new Option(labels.subtitleOff, ''));
        subtitleLabels.forEach((label, index) => select.add(new Option(label, String(index))));
        const status = element('span', notices);
        status.setAttribute('role', 'status');
        status.hidden = true;
        const setStatus = message => {
            status.textContent = message;
            status.hidden = !message;
        };
        const fontSize = field(labels.subtitle_size, 'input');
        fontSize.type = 'number';
        fontSize.min = labels.subtitleScaleMin;
        fontSize.max = labels.subtitleScaleMax;
        fontSize.step = 1;
        let savedScale = labels.subtitleScale;
        const viewport = video.parentElement;
        const fontStyle = document.createElement('style');
        root.append(fontStyle);
        const selector = `#${CSS.escape(id)} video.mdc-plain-subtitles::cue, ` +
            `#${CSS.escape(id)} .mdc-video-text-subtitles`;
        const validFontSize = () => fontSize.validity.valid && Number.isInteger(fontSize.valueAsNumber);
        const updateFontSize = () => {
            const percent = validFontSize() ? fontSize.valueAsNumber : savedScale;
            // Use 60px at 1920 × 1080 and keep text readable in smaller windows.
            const scale = Math.min(viewport.clientWidth / 1920, viewport.clientHeight / 1080);
            const baseSize = Math.max(27, 60 * scale);
            const rule = `${selector}{font-size:${baseSize * percent / 100}px}`;
            if (fontStyle.textContent !== rule) fontStyle.textContent = rule;
        };
        fontSize.value = savedScale;
        updateFontSize();
        fontSize.oninput = updateFontSize;
        fontSize.onchange = () => {
            if (!validFontSize()) fontSize.value = savedScale;
            updateFontSize();
            if (fontSize.valueAsNumber === savedScale) return;
            savedScale = fontSize.valueAsNumber;
            root.dispatchEvent(new CustomEvent('mdcsubtitlefontscale', {detail: savedScale}));
        };
        let serial = 0;
        let subtitleTimer;
        let autoDeadline = 0;
        let mediaReady = !labels.deferPlayback;
        let pendingSubtitle;
        let track;
        let objectURL;
        let cues = [];
        let cueShift;
        // Keep automatic WebVTT cues clear of the controls, including in fullscreen.
        let automatic = [];
        const textOverlay = element('div', viewport);
        textOverlay.className = 'mdc-video-text-subtitles';
        let overlayTrack = null, displayedCues = [];
        syncText = () => {
            const suspended = video.error || video.seeking || switchingSource || pendingSeek !== null ||
                queuedJump !== null || locating;
            if (track && cues.length) {
                track.track.mode = overlayTrack || suspended ? 'hidden' : 'showing';
            }
            const now = video.currentTime;
            const active = suspended ? [] : Array.from(overlayTrack?.activeCues || [])
                .filter(cue => cue.startTime <= now && now < cue.endTime);
            if (active.length === displayedCues.length && active.every((cue, i) => cue === displayedCues[i])) return;
            displayedCues = active;
            textOverlay.replaceChildren(...active.map(cue => {
                const line = document.createElement('div');
                line.append(cue.getCueAsHTML());
                return line;
            }));
        };
        const bitmap = document.createElement('div');
        bitmap.className = 'mdc-video-pgs';
        bitmap.setAttribute('aria-hidden', 'true');
        viewport.append(bitmap);
        let bitmapFrames, bitmapURL, bitmapRequest, bitmapTick, bitmapPoll, bitmapComplete;
        let visibleFrame, visibleLayers, preparedFrame, preparedLayers;
        const bitmapLayers = ([, width, height, layers]) => layers.map(([image, x, y, w, h]) => {
            const img = document.createElement('img');
            img.alt = '';
            Object.assign(img.style, {left: `${x / width * 100}%`, top: `${y / height * 100}%`,
                width: `${w / width * 100}%`, height: `${h / height * 100}%`});
            img.src = bitmapURL + '?image=' + image;
            return img;
        });
        resetBitmap = () => {
            if (visibleFrame) bitmap.replaceChildren();
            visibleFrame = null;
        };
        const bitmapTime = position => position - Number(delay.value || 0);
        const nextBitmapIndex = now => {
            let lo = 0, hi = bitmapFrames.length;
            while (lo < hi) {
                const mid = (lo + hi) >>> 1;
                if (bitmapFrames[mid][0] <= now) lo = mid + 1;
                else hi = mid;
            }
            return lo;
        };
        const prepareBitmap = frame => {
            if (frame === preparedFrame) return;
            preparedFrame = frame;
            preparedLayers = frame ? bitmapLayers(frame) : [];
            for (const img of preparedLayers) img.decode().catch(() => {});
        };
        prepareSeekSubtitle = target => {
            const now = bitmapTime(target);
            if (!bitmapFrames || (!bitmapComplete && now > bitmapFrames.at(-1)[0])) return;
            prepareBitmap(bitmapFrames[nextBitmapIndex(now) - 1]);
        };
        const syncBitmap = () => {
            if (!bitmapFrames || switchingSource || pendingSeek !== null || video.readyState < 2 || video.error || video.ended ||
                video.seeking || queuedJump !== null || locating) return resetBitmap();
            const now = bitmapTime(base + video.currentTime);
            // Hide the last frame when seeking beyond the decoded range.
            if (!bitmapComplete && now > bitmapFrames.at(-1)?.[0] + 2) return resetBitmap();
            let next = nextBitmapIndex(now);
            const frame = bitmapFrames[next - 1];
            if (frame !== visibleFrame) {
                visibleFrame = frame;
                visibleLayers = !frame ? [] : frame === preparedFrame ? preparedLayers : bitmapLayers(frame);
                bitmap.replaceChildren(...visibleLayers);
            }
            // Skip clear-screen frames and fetch and decode the next subtitle in advance.
            // Mount the prepared nodes when the subtitle is due.
            while (next < bitmapFrames.length && !bitmapFrames[next][3].length) next++;
            prepareBitmap(bitmapFrames[next]);
        };
        seekSubtitleReady = () => {
            if (!bitmapFrames || (!bitmapComplete && bitmapTime(base + video.currentTime) > bitmapFrames.at(-1)[0])) return true;
            syncBitmap();
            return !visibleFrame || visibleLayers.every(img => img.complete);
        };
        const frameClock = video.requestVideoFrameCallback && video.cancelVideoFrameCallback;
        const cancelBitmapTick = () => {
            if (bitmapTick == null) return;
            if (frameClock) video.cancelVideoFrameCallback(bitmapTick);
            else cancelAnimationFrame(bitmapTick);
            bitmapTick = null;
        };
        const tickBitmap = () => {
            cancelBitmapTick();
            syncBitmap();
            if (bitmapFrames && !video.paused && !video.ended) {
                bitmapTick = frameClock ? video.requestVideoFrameCallback(tickBitmap) : requestAnimationFrame(tickBitmap);
            }
        };
        video.addEventListener('loadeddata', () => {
            tickBitmap();
            syncText();
        }, {signal: events.signal});
        for (const event of ['seeked', 'seeking', 'play', 'pause', 'ended', 'error', 'emptied']) {
            video.addEventListener(event, tickBitmap, {signal: events.signal});
            video.addEventListener(event, syncText, {signal: events.signal});
        }
        const positionSubtitles = () => {
            updateFontSize();
            const width = viewport.clientWidth, height = viewport.clientHeight;
            if (!width || !height || !video.videoWidth || !video.videoHeight) return;
            // Match the WebVTT viewport to the decoded frame, excluding letterboxing.
            const scale = Math.min(width / video.videoWidth, height / video.videoHeight);
            const frameHeight = video.videoHeight * scale;
            video.style.width = video.videoWidth * scale + 'px';
            video.style.height = frameHeight + 'px';
            bitmap.style.width = video.style.width;
            bitmap.style.height = video.style.height;
            const frameBottom = (height - frameHeight) / 2;
            const plain = video.classList.contains('mdc-plain-subtitles');
            // Anchor unstyled subtitles 9% above the bottom so toggling the controls does not move them.
            const line = plain ? 91 : Math.max(40, Math.min(85,
                100 * (1 - (bar.offsetHeight + 16 - frameBottom) / frameHeight)));
            textOverlay.style.width = video.style.width;
            textOverlay.style.bottom = `${frameBottom + frameHeight * (1 - line / 100)}px`;
            for (const cue of automatic) {
                cue.snapToLines = false;
                cue.lineAlign = 'end';
                cue.line = line;
            }
        };
        const layout = new ResizeObserver(positionSubtitles);
        layout.observe(viewport);
        video.addEventListener('resize', positionSubtitles, {signal: events.signal});
        video.addEventListener('loadedmetadata', positionSubtitles, {signal: events.signal});
        layout.observe(bar);
        events.signal.addEventListener('abort', () => layout.disconnect(), {once: true});
        retime = () => {
            const shift = Number(delay.value || 0) - base;
            syncBitmap();
            if (!cues.length || shift === cueShift) return;
            cueShift = shift;
            const textTrack = track?.track;
            for (const [cue, start, end] of cues) {
                if (end + shift <= 0) {
                    // Skip cues that ended before this segment so they do not pile up at time zero.
                    if (cue.track === textTrack) textTrack.removeCue(cue);
                    continue;
                }
                cue.startTime = Math.max(0, start + shift);
                cue.endTime = end + shift;
                if (!cue.track) textTrack.addCue(cue);
            }
            syncText();
        };
        clearSubtitle = () => {
            clearTimeout(subtitleTimer);
            pendingSubtitle = null;
            bitmapRequest?.abort();
            bitmapRequest = bitmapFrames = bitmapURL = null;
            preparedFrame = preparedLayers = null;
            cancelBitmapTick();
            clearTimeout(bitmapPoll);
            resetBitmap();
            video.classList.remove('mdc-plain-subtitles');
            fontSize.parentElement.hidden = false;
            automatic = [];
            cues = [];
            cueShift = undefined;
            if (overlayTrack) overlayTrack.removeEventListener('cuechange', syncText);
            overlayTrack = null;
            syncText();
            if (track) { track.track.mode = 'disabled'; track.remove(); track = null; }
            if (objectURL) { URL.revokeObjectURL(objectURL); objectURL = null; }
        };
        let autoSelecting = true;
        const choose = index => {
            serial++;
            clearSubtitle();
            select.value = index < 0 ? '' : String(index);
            setStatus(index === -1 ? '' : labels.subtitleLoading);
            if (index >= 0) {
                const pgs = labels.pgsTracks.includes(index);
                fontSize.parentElement.hidden = pgs;
                const budget = pgs ? 125000 : 65000;
                if (autoSelecting && (!autoDeadline || pgs)) {
                    autoDeadline = Math.max(autoDeadline, performance.now() + budget);
                }
                const timeout = autoSelecting ? Math.min(budget, autoDeadline - performance.now()) : budget;
                subtitleTimer = setTimeout(() => {
                    autoSelecting = false;
                    choose(-1);
                    setStatus(labels.subtitleFailed);
                }, timeout);
            }
            root.dispatchEvent(new CustomEvent('mdcsubtitlechange', {detail: {index, serial}}));
        };
        const failed = (message = labels.subtitleFailed) => {
            const next = labels.subtitleOrder[labels.subtitleOrder.indexOf(Number(select.value)) + 1];
            if (autoSelecting && next !== undefined && performance.now() < autoDeadline) return choose(next);
            choose(-1);
            setStatus(message);
        };
        select.onchange = () => {
            autoSelecting = false;
            choose(select.value === '' ? -1 : Number(select.value));
        };
        cycleSubtitle = () => {
            select.selectedIndex = (select.selectedIndex + 1) % select.options.length;
            select.onchange();
        };
        const attachTrack = ({text, embedded}, retry) => {
            clearSubtitle();
            // Preserve WebVTT STYLE blocks and skip the user's plain-text font scaling.
            const styled = /(?:^|\n[ \t]*\n)STYLE[ \t]*\n/.test(text);
            video.classList.toggle('mdc-plain-subtitles', !styled);
            fontSize.parentElement.hidden = styled;
            const selectedTrack = document.createElement('track');
            track = selectedTrack;
            track.kind = 'subtitles';
            track.label = subtitleLabels[Number(select.value)];
            track.srclang = 'und';
            objectURL = URL.createObjectURL(new Blob([text], {type: 'text/vtt'}));
            track.src = objectURL;
            track.addEventListener('load', () => {
                if (track !== selectedTrack) return;
                clearTimeout(subtitleTimer);
                cues = Array.from(track.track.cues || [], c => [c, c.startTime, c.endTime]);
                if (!cues.length) return failed();
                autoSelecting = false;
                // Lay out plain-text cues on a separate layer so font size and bottom spacing follow the window size.
                if (!styled && !/<(?:\d+:)?\d{2}:\d{2}\.\d{3}>/.test(text) &&
                    cues.every(([cue]) => cue.vertical === '' && cue.align === 'center' &&
                        (embedded || (cue.line === 'auto' && cue.position === 'auto' &&
                            cue.size === 100 && !cue.region)))) {
                    overlayTrack = track.track;
                    overlayTrack.addEventListener('cuechange', syncText);
                    positionSubtitles();
                    retime();
                    setStatus('');
                    return;
                }
                automatic = cues.map(([cue]) => cue).filter(cue => {
                    if (!embedded) return cue.line === 'auto' && !cue.region;
                    // Use the same bottom-centered layout as external SRT for embedded tracks.
                    // Ignore cue positions and regions from the embedded track.
                    cue.region = null;
                    cue.vertical = '';
                    cue.position = 'auto';
                    cue.positionAlign = 'auto';
                    cue.size = 100;
                    cue.align = 'center';
                    return true;
                });
                positionSubtitles();
                retime();
                setStatus('');
            }, {once: true});
            const recover = () => {
                if (track !== selectedTrack) return;
                if (retry) attachTrack({text, embedded}, false);
                else failed();
            };
            track.addEventListener('error', recover, {once: true});
            const timeout = autoSelecting ? Math.min(5000, autoDeadline - performance.now()) : 5000;
            subtitleTimer = setTimeout(recover, timeout);
            video.append(track);
            track.track.mode = 'hidden';
        };
        const attachSubtitle = detail => {
            if (!detail.pgs) return attachTrack(detail, true);
            const request = bitmapRequest = new AbortController();
            const url = (window.path_prefix || '') + detail.pgs;
            const frames = [];
            let after = 0;
            bitmapComplete = false;
            const current = () => request === bitmapRequest && detail.serial === serial;
            const poll = async () => {
                try {
                    const response = await fetch(url + '?after=' + after, {signal: request.signal});
                    if (!response.ok) throw new Error();
                    const batch = await response.json();
                    if (!current()) return;
                    const following = batch.next > after;
                    after = batch.next;
                    frames.push(...batch.frames);
                    if (following) frames.sort((a, b) => a[0] - b[0]);
                    bitmapComplete = batch.status === 'complete';
                    if (!bitmapFrames && batch.frames.some(frame => frame[3].length)) {
                        bitmapFrames = frames;
                        bitmapURL = url;
                        clearTimeout(subtitleTimer);
                        autoSelecting = false;
                        setStatus('');
                        positionSubtitles();
                    }
                    if (batch.status === 'failed') {
                        if (!bitmapFrames) return failed();
                        // Keep displaying fully decoded subtitles if a later display set fails to decode.
                        setStatus(labels.subtitleFailed);
                        tickBitmap();
                        return;
                    }
                    if (following || bitmapComplete) {
                        if (playAfterSeek !== null) prepareSeekSubtitle(position());
                        tickBitmap();
                    }
                    if (!bitmapComplete) bitmapPoll = setTimeout(poll, following ? 100 : 500);
                } catch {
                    if (current()) failed();
                }
            };
            void poll();
        };
        root.addEventListener('mdcsubtitleresult', ({detail}) => {
            if (detail.serial !== serial || select.value === '') return;
            if (!detail.text && !detail.pgs) return failed(detail.missing ? labels.subtitleMissing : undefined);
            if (mediaReady) void attachSubtitle(detail);
            else pendingSubtitle = detail;
        });
        // Extract subtitles while probing the video, then mount them after the initial source change.
        // Manually switching tracks or closing the player clears pending subtitles.
        if (!mediaReady) root.addEventListener('mdcmediainfo', () => {
            mediaReady = true;
            if (pendingSubtitle) void attachSubtitle(pendingSubtitle);
        }, {once: true});
        choose(labels.subtitleOrder[0]);
    }
    const format = value => {
        const seconds = Math.floor(Number.isFinite(value) ? value : 0);
        return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
    };
    const update = () => {
        const playing = wantsPlayback();
        setIcon(play, playing ? 'pause' : 'play_arrow');
        const label = playing ? labels.pause : labels.play;
        if (play.title !== label) {
            play.title = label;
            play.setAttribute('aria-label', label);
        }
        if (video.readyState && !video.error && playAfterSeek === null && !video.seeking) {
            lastTime = base + video.currentTime;
        }
        seek.disabled = !duration();
        if (!seek.matches(':active')) seek.value = seek.disabled ? 0 : position() / duration() * 1000;
        seek.style.setProperty('--seek-progress', `${seek.value / 10}%`);
        const stamp = `${format(position())} / ${format(duration())}`;
        if (time.textContent !== stamp) time.textContent = stamp;
        setIcon(mute, isMuted() || !video.volume ? 'volume_off' : 'volume_up');
        volume.value = isMuted() ? 0 : video.volume;
    };
    let timer;
    const controlAreas = [bar, root.querySelector('.mdc-video-titlebar')].filter(Boolean);
    let mouseInPlayer = false;
    const activePointers = new Set();
    const insideControls = target => controlAreas.some(area => area.contains(target));
    const controlsInUse = () => activePointers.size ||
        (mouseInPlayer && controlAreas.some(area => area.matches(':hover'))) ||
        controlAreas.some(area => area.querySelector(':focus-visible')) || !menu.hidden;
    const show = () => {
        clearTimeout(timer);
        if (!root.isConnected) return;
        root.classList.add('mdc-controls-visible');
        if (!video.paused) timer = setTimeout(() => {
            if (!video.paused && !controlsInUse()) root.classList.remove('mdc-controls-visible');
        }, 1500);
    };
    let repairReported = false, repairTimer;
    listen(video, 'playing', () => {
        if (repairReported || !info.repair_pts || !copying || video.error || video.paused ||
            video.readyState < 2 || video.currentSrc !== video.src) return;
        repairReported = true;
        const notice = element('span', notices);
        notice.setAttribute('role', 'status');
        notice.textContent = labels.repairPts;
        repairTimer = setTimeout(() => notice.remove(), 3000);
    });
    const useNativeControls = () => {
        root.classList.add('mdc-native-player');
        show();
    };
    if (labels.nativeWindow) useNativeControls();
    // Quasar closes the dialog on Esc keyup, so consume both key events when exiting fullscreen.
    let exitingFullscreen = false;
    const handleEscape = event => {
        if (event.code !== 'Escape' || (!nativeFullscreen && !exitingFullscreen)) return;
        event.preventDefault();
        event.stopImmediatePropagation();
        exitingFullscreen = event.type === 'keydown';
        if (exitingFullscreen && nativeFullscreen) fullscreen();
    };
    for (const event of ['keydown', 'keyup']) {
        window.addEventListener(event, handleEscape, {capture: true, signal: events.signal});
    }
    root.tabIndex = -1;
    const changeVolume = amount => {
        video.volume = Math.max(0, Math.min(1, video.volume + amount));
        setMuted(false);
    };
    const changeDelay = amount => {
        if (delay.parentElement.hidden) return;
        delay.value = Math.max(-600, Math.min(600, Math.round((Number(delay.value) + amount) * 10) / 10));
        retime();
    };
    const cycleAudio = () => {
        if (source.parentElement.hidden || source.disabled || source.options.length < 2) return;
        const next = 1 + Math.max(0, source.selectedIndex) % (source.options.length - 1);
        if (next === source.selectedIndex) return;
        source.selectedIndex = next;
        source.onchange();
    };
    const shortcuts = {
        Space: toggle,
        ArrowUp: () => changeVolume(0.05),
        ArrowDown: () => changeVolume(-0.05),
        KeyF: fullscreen,
        KeyM: () => setMuted(!isMuted()),
        KeyS: cycleSubtitle,
        KeyA: cycleAudio,
        BracketLeft: () => changeRate(-0.25),
        BracketRight: () => changeRate(0.25),
        KeyZ: () => changeDelay(-0.1),
        KeyX: () => changeDelay(0.1),
        KeyI: () => settings.click(),
        ...(labels.following && {KeyN: () => episode('mdcnext')}),
        ...(labels.previous && {KeyP: () => episode('mdcprevious')}),
    };
    root.addEventListener('keydown', event => {
        if (event.altKey || event.metaKey || event.shiftKey || event.isComposing) return;
        if (event.target.closest('select, textarea, input, [contenteditable]:not([contenteditable="false"])')) return;
        if (event.code === 'Space' && event.target.closest('button')) return;
        const horizontal = ['ArrowLeft', 'ArrowRight'].includes(event.code);
        if (event.ctrlKey && !horizontal) return;
        const action = shortcuts[event.code];
        if (!horizontal && !action) return;
        event.preventDefault();
        event.stopPropagation();
        if (horizontal) {
            if (duration()) {
                const step = event.ctrlKey ? 30 : 5;
                jump(position() + (event.code === 'ArrowLeft' ? -step : step));
            }
        } else if (!event.repeat || ['ArrowUp', 'ArrowDown', 'KeyZ', 'KeyX'].includes(event.code)) {
            action();
        }
        show();
    }, {capture: true, signal: events.signal});
    root.focus({preventScroll: true});
    for (const event of ['timeupdate', 'loadedmetadata', 'durationchange', 'volumechange']) listen(video, event, update);
    listen(video, 'ratechange', updateRate);
    for (const event of ['play', 'pause', 'ended']) listen(video, event, () => { update(); show(); });
    for (const area of controlAreas) {
        listen(area, 'pointerleave', show);
    }
    const captured = {capture: true, signal: events.signal};
    root.addEventListener('pointerdown', event => {
        if (insideControls(event.target)) activePointers.add(event.pointerId);
        else if (insideControls(document.activeElement)) root.focus({preventScroll: true});
        show();
    }, captured);
    for (const event of ['pointerup', 'pointercancel']) window.addEventListener(event, e => {
        if (activePointers.delete(e.pointerId)) show();
    }, captured);
    listen(window, 'blur', () => {
        activePointers.clear();
        mouseInPlayer = false;
        show();
    });
    const pointerActivity = event => {
        mouseInPlayer = event.pointerType !== 'touch';
        show();
    };
    listen(root, 'pointerenter', pointerActivity);
    listen(root, 'pointermove', pointerActivity);
    listen(root, 'pointerleave', () => {
        mouseInPlayer = false;
        show();
    });
    for (const event of ['focusin', 'keydown', 'input', 'change']) {
        root.addEventListener(event, show, captured);
    }
    listen(root, 'focusout', () => queueMicrotask(() => {
        // Keep the native controls hidden when hiding them causes a button to lose focus.
        if (root.classList.contains('mdc-controls-visible')) show();
    }));
    listen(video, 'click', toggle);
    const cleanup = () => {
        if (stopped) return;
        stopped = true;
        clearTimeout(timer);
        clearTimeout(repairTimer);
        cancelSeek();
        clearSubtitle();
        events.abort();
        observer.disconnect();
        video.pause();
        video.removeAttribute('src');
        video.load();
    };
    const observer = new MutationObserver(() => { if (!root.isConnected) cleanup(); });
    observer.observe(document.body, {childList: true, subtree: true});
    listen(root, 'mdcplayerclose', cleanup);
    listen(root, 'mdcprobe', async () => {
        let detail = {};
        try {
            const response = await fetch(original + '?probe', {signal: events.signal});
            if (response.ok) detail = await response.json();
        } catch { /* Native playback remains available. */ }
        if (!stopped && root.isConnected) root.dispatchEvent(new CustomEvent('mdcmediainfo', {detail}));
    });
    if (direct) {
        video.src = original;
        video.play().catch(show);
    } else report(labels.reading);
    root.dispatchEvent(new CustomEvent('mdcprobe'));
    update();
    show();
}
