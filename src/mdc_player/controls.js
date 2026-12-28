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
        swap_horiz: 'M6.99 11 3 15l3.99 4v-3H14v-2H6.99v-3zM21 9l-3.99-4v3H10v2h7.01v3L21 9z',
        play_arrow: 'M8 5v14l11-7z',
        pause: 'M6 5h4v14H6zm8 0h4v14h-4z',
        camera: 'M2 6h5l2-3h6l2 3h5v15H2zm10 2a5 5 0 1 0 0 10 5 5 0 1 0 0-10zm0 2a3 3 0 1 1 0 6 3 3 0 1 1 0-6z',
        clock: 'M12 2a10 10 0 1 0 0 20 10 10 0 1 0 0-20zm0 2a8 8 0 1 1 0 16 8 8 0 1 1 0-16zm-1 2h2v6l4 2-1 2-5-3z',
        stats: 'M3 20V10h4v10zm7 0V4h4v16zm7 0v-7h4v7z',
        content_copy: 'M15 2H5a2 2 0 0 0-2 2v12h2V4h10V2zm4 4H9a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2zm0 14H9V8h10v12z',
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
    let download = {active: labels.partial, revision: 0};
    let waitingAt = null, resumeDownload = true, availableEnd = 0, loadedRevision = 0;
    let watchTimer, watching = false, observations = 0, probing = false, lastProbe = 0;
    const toggle = () => {
        if (waitingAt !== null) {
            resumeDownload = !resumeDownload;
            update();
            if (resumeDownload) continueDownload();
            return;
        }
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
    const elapsedText = document.createTextNode(''), durationText = document.createTextNode('');
    const divider = document.createElement('span');
    divider.className = 'mdc-time-divider';
    divider.textContent = ' / ';
    time.append(elapsedText, divider, durationText);
    const clockRow = document.createElement('div');
    clockRow.className = 'mdc-clock-row';
    clockRow.append(time);
    buttons.append(clockRow);
    const seek = document.createElement('input');
    seek.type = 'range'; seek.min = 0; seek.max = 1000; seek.value = 0;
    seek.setAttribute('aria-label', labels.seek);
    // A partial file's thumb can preview a target, but only verified playback
    // advances the fill. Commit on change, even if the range is still :active.
    let previewingSeek = false;
    seek.oninput = () => {
        previewingSeek = true;
        if (download.active) return;
        seek.style.setProperty('--seek-progress', `${seek.value / 10}%`);
        if (!copying && duration()) jump(seek.value / 1000 * duration());
    };
    seek.className = 'mdc-video-seek';
    bar.prepend(seek);
    const mute = button('volume_up', labels.volume, () => setMuted(!isMuted()));
    mute.classList.add('mdc-mute');
    let lastVolume;
    const volume = document.createElement('input');
    volume.type = 'range'; volume.min = 0; volume.max = 1; volume.step = .01;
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
    let info = {}, base = 0, copying = false, chosen = -1, tried = false, encoding = '', triedGPU = false, triedCPU = false;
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
    const wantsPlayback = () => waitingAt !== null ? resumeDownload : playAfterSeek ?? !video.paused;
    const showSeekLoading = () => {
        if (!seekLoading.firstChild && video.readyState >= 2 && video.videoWidth && video.videoHeight) {
            const frame = document.createElement('canvas');
            const scale = Math.min(1, 1920 / Math.max(video.videoWidth, video.videoHeight));
            frame.width = Math.round(video.videoWidth * scale);
            frame.height = Math.round(video.videoHeight * scale);
            try {
                frame.getContext('2d').drawImage(video, 0, 0, frame.width, frame.height);
                seekLoading.append(frame);
            } catch {
                // A decoder reset can invalidate the frame. Keep the spinner usable.
            }
        }
        seekLoading.hidden = false;
    };
    const cancelSeek = (keepFrame = false) => {
        clearTimeout(seekRetry);
        seekRetry = undefined;
        clearTimeout(seekTimeout);
        clearTimeout(jumpTimer);
        locating?.abort();
        locating = queuedJump = pendingSeek = playAfterSeek = null;
        stopPreroll();
        if (!keepFrame) {
            seekLoading.hidden = true;
            seekLoading.replaceChildren();
        }
    };
    const finishSeek = () => {
        const resume = playAfterSeek;
        cancelSeek();
        if (resume && !video.error) video.play().catch(show);
        update();
    };
    const failSeek = () => {
        if (encoding === 'gpu' && nextEncoding()) {
            recoverPlayback({code: 4, when: position(), resume: wantsPlayback()});
            return;
        }
        finishSeek();
        report(labels.failed);
        show();
    };
    const position = () => waitingAt ?? queuedJump ?? (base + (pendingSeek ?? video.currentTime));
    const duration = () => Math.max(download.active ? availableEnd : 0, (copying ? info.duration :
        (Number.isFinite(video.duration) ? video.duration : info.duration)) || 0);
    const clamp = seconds => Math.max(0, Math.min(seconds, duration() ? Math.max(0, duration() - 0.05) : seconds));
    const menu = document.createElement('section');
    menu.className = 'mdc-player-panel mdc-playback-menu';
    menu.setAttribute('aria-label', labels.settings);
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
        const row = element('label', menu);
        element('span', row, title);
        const control = element(type, row);
        control.setAttribute('aria-label', title);
        return control;
    };
    const streamHeader = element('header', menu);
    streamHeader.className = 'mdc-panel-heading mdc-stream-header';
    const mode = element('strong', streamHeader, labels.stream + ' · ' + labels.direct);
    const streamActions = element('span', streamHeader);
    streamActions.className = 'mdc-stream-actions';
    const changeMode = element('button', streamActions);
    changeMode.className = 'mdc-change-mode';
    changeMode.type = 'button';
    changeMode.hidden = true;
    const changeModeIcon = element('span', changeMode);
    setIcon(changeModeIcon, 'swap_horiz');
    const changeModeLabel = element('span', changeMode, labels.remux);
    const closeSettings = element('button', streamActions, '×');
    closeSettings.className = 'mdc-close-settings';
    closeSettings.type = 'button';
    closeSettings.setAttribute('aria-label', labels.settings + ' · ' + labels.close);
    closeSettings.onclick = () => {
        settings.click();
        settings.focus();
    };
    const summary = element('div', menu);
    const currentAudio = element('div', menu);
    // Only known codec identifiers become display text or clipboard content.
    const codecNames = new Map(Object.entries({
        h264: 'H.264', hevc: 'HEVC', av1: 'AV1', vp9: 'VP9', vp8: 'VP8',
        mpeg4: 'MPEG-4 Part 2', mpeg2video: 'MPEG-2', mpeg1video: 'MPEG-1',
        h263: 'H.263', vc1: 'VC-1', wmv3: 'WMV3', mjpeg: 'MJPEG',
        theora: 'Theora', prores: 'ProRes', ffv1: 'FFV1', vvc: 'VVC',
        aac: 'AAC', ac3: 'AC-3', eac3: 'E-AC-3', dts: 'DTS', truehd: 'TrueHD',
        opus: 'Opus', vorbis: 'Vorbis', mp3: 'MP3', mp2: 'MP2', flac: 'FLAC',
        alac: 'ALAC', pcm_s16le: 'PCM', pcm_s24le: 'PCM', pcm_s32le: 'PCM',
    }));
    const codecDisplay = (original, output) => {
        const from = codecNames.get(original) || '—';
        return output && original !== output ? `${from} → ${codecNames.get(output) || '—'}` : from;
    };
    const videoCodec = () => codecDisplay(info.codec, encoding ? 'h264' : null);
    const audioCodec = (track, converted) => codecDisplay(track?.codec, converted ? 'aac' : null);
    const describeVideo = () => {
        const width = info.width || video.videoWidth;
        const height = info.height || video.videoHeight;
        const hdr = {smpte2084:'HDR PQ', 'arib-std-b67':'HDR HLG'}[info.transfer];
        const details = [info.codec || encoding ? videoCodec() : '', width && height ? width + ' × ' + height : '',
            encoding ? 'yuv420p' : info.pixel, !encoding && hdr, !encoding && info.bitrate ? (info.bitrate / 1e6).toFixed(2) + ' Mb/s' : ''].filter(Boolean);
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
    // A browser failure is remembered for this source only. A download can
    // become eligible again when it completes.
    let directFailed = false;
    const directAllowed = () => labels.preferDirect && !directFailed && !download.active;
    const directOption = new Option(labels.direct, '');
    const updateSourceOptions = () => {
        if (!info.remux) return;
        const allowDirect = directAllowed();
        const multiple = info.audio?.length > 1;
        if (allowDirect && !directOption.parentElement) source.add(directOption, 0);
        else if (!allowDirect) directOption.remove();
        source.value = copying || !allowDirect ? String(chosen) : '';
        source.parentElement.hidden = !multiple;
        changeMode.hidden = multiple || !allowDirect;
    };
    changeMode.onclick = () => {
        if (!directAllowed()) return;
        source.value = copying ? '' : String(chosen);
        source.onchange();
    };
    const delay = field(labels.offset, 'input');
    delay.type = 'number'; delay.min = -600; delay.max = 600; delay.step = 0.1; delay.value = 0;
    delay.parentElement.hidden = !subtitleLabels.length;
    let retime = () => {}, cycleSubtitle = () => {}, resetBitmap = () => {}, syncText = () => {};
    let switchingSource = false;
    let stopTranscodeFeed;
    const webKit = navigator.vendor === 'Apple Computer, Inc.';
    const transcodeURL = (url, hasAudio) => {
        const type = 'video/mp4; codecs="avc1.640028' + (hasAudio ? ', mp4a.40.2' : '') + '"';
        if (!webKit || !window.MediaSource?.isTypeSupported(type)) return url;

        // WebKit requires a byte-range response for native video URLs. Feed the
        // live H.264 fragments to its media decoder through a SourceBuffer.
        const media = new MediaSource();
        const objectURL = URL.createObjectURL(media);
        const controller = new AbortController();
        const {signal} = controller;
        stopTranscodeFeed = () => {
            controller.abort();
            URL.revokeObjectURL(objectURL);
            stopTranscodeFeed = undefined;
        };
        media.addEventListener('sourceopen', async () => {
            try {
                const buffer = media.addSourceBuffer(type);
                const response = await fetch(url, {signal});
                if (!response.ok || !response.body) throw new Error('Transcode stream unavailable');
                const reader = response.body.getReader();
                const updateBuffer = operation => new Promise(resolve => {
                    buffer.onupdateend = resolve;
                    operation();
                });
                signal.addEventListener('abort', () => buffer.onupdateend?.(), {once: true});
                while (!signal.aborted) {
                    const ranges = buffer.buffered;
                    if (ranges.length && ranges.end(ranges.length - 1) > video.currentTime + 12) {
                        await new Promise(resolve => setTimeout(resolve, 250));
                        continue;
                    }
                    if (ranges.length && ranges.start(0) < video.currentTime - 20) {
                        await updateBuffer(() => buffer.remove(0, video.currentTime - 15));
                        if (signal.aborted) return;
                    }
                    const {done, value} = await reader.read();
                    if (signal.aborted) return;
                    if (done) {
                        if (!buffer.buffered.length) throw new Error('Transcode stream contained no playable fragments');
                        media.endOfStream();
                        return;
                    }
                    await updateBuffer(() => buffer.appendBuffer(value));
                }
            } catch {
                if (signal.aborted) return;
                stopTranscodeFeed();
                if (queuedJump === null && !locating && root.isConnected) {
                    recoverPlayback({code: 4, when: position(), resume: wantsPlayback() || !video.readyState});
                }
            }
        }, {once: true, signal});
        return objectURL;
    };
    delay.oninput = () => { if (delay.validity.valid) retime(); };
    const switchSource = (value, when, playAfter, origin = when, inputStart = when, transcode = '') => {
        loadedRevision = download.revision;
        loadedEnd = availableEnd;
        switchingSource = true;
        syncText();
        resetBitmap();
        queuedJump = null;
        copying = value !== '';
        encoding = copying ? transcode : '';
        chosen = copying ? Number(value) : (info.audio?.find(a => a.default) || info.audio?.[0])?.index ?? -1;
        source.value = value;
        const converted = encoding || info.audio?.find(a => a.index === chosen)?.transcode;
        const stream = copying ? 'fMP4 · ' + (encoding ? encodingLabel() : converted ? labels.convert : labels.remux) : labels.direct;
        mode.textContent = labels.stream + ' · ' + stream;
        setIcon(changeModeIcon, copying ? 'play_arrow' : 'swap_horiz');
        changeModeLabel.textContent = copying ? labels.direct : labels.remux;
        base = copying ? origin : 0;
        pendingSeek = copying ? (origin < when ? when - origin : null) : when;
        video.autoplay = false;
        if (playAfterSeek !== null) video.preload = 'auto';
        video.defaultPlaybackRate = video.playbackRate;
        const params = new URLSearchParams({audio: chosen, start: inputStart});
        if (encoding) params.set('mode', encoding);
        stopTranscodeFeed?.();
        const url = copying ? original + '?' + params : original;
        video.src = encoding ? transcodeURL(url, chosen >= 0) : url;
        video.load();
        report('');
        describeVideo();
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
    const seekStream = (value, target, playAfter, reuseBuffer = false, transcode = download.active ? '' : encoding) => {
        const relative = target - base;
        const buffered = value !== '' && reuseBuffer && encoding === transcode && Number(value) === chosen && !switchingSource && !video.error &&
            containsTime(video.buffered, relative);
        const immediate = buffered && containsTime(video.seekable, relative);
        // Keep the original still across repeated jumps while the decoder reloads.
        cancelSeek(!immediate);
        resetBitmap();
        if (immediate) {
            prepareSeekSubtitle(target);
            video.currentTime = relative;
            if (playAfter && video.paused) video.play().catch(show);
            update();
            return;
        }
        const prerollBuffered = buffered && relative >= video.currentTime && relative - video.currentTime <= 2;
        playAfterSeek = playAfter;
        showSeekLoading();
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
                if (!transcode && value !== '' && target) void locateStream(value, target);
                else switchSource(value, target, wantsPlayback(), target, target, transcode);
            }, 250);
        }
        syncText();
        update();
    };
    let island = null, loadedEnd = 0, checkTimer, checkingTarget = null, checkId = 0;
    const readWindow = async target => {
        try {
            const response = await fetch(original + '?check_seek=' + target,
                {signal: events.signal, cache: 'no-store'});
            if (response.status === 429 && checkingTarget === target) {
                await new Promise(resolve => setTimeout(resolve, 350));
                if (checkingTarget === target && !stopped) {
                    const retry = await fetch(original + '?check_seek=' + target,
                        {signal: events.signal, cache: 'no-store'});
                    if (retry.ok) return await retry.json();
                }
            }
            if (response.ok) return await response.json();
        } catch { /* Keep playing at the old position on failure. */ }
        return null;
    };
    const extendWindow = async () => {
        const current = island;
        if (!current?.more || current.busy || checkingTarget !== null ||
                current.end - position() > 6) return;
        current.busy = true;
        const result = await readWindow(current.start);
        current.busy = false;
        if (current !== island || !result || result.end <= current.end) return;
        Object.assign(current, result);
        paintDownload();
        if (waitingAt !== null && current.end > waitingAt + 1) {
            continueDownload();
        }
    };
    const jump = (seconds, checked = false) => {
        const id = ++checkId;
        clearTimeout(checkTimer);
        checkingTarget = null;
        if (message.textContent === labels.seeking || message.textContent === labels.unavailable) report('');
        const target = clamp(seconds);
        const indexed = download.active && Number.isFinite(download.playable);
        const beyond = indexed ? target > download.playable : target > availableEnd;
        const inWindow = island && target >= island.start && target < island.end &&
            (target <= island.end - 1 || !island.more);
        if (download.active && beyond && !inWindow) {
            if (indexed && !checked) {
                checkingTarget = target;
                update();
                checkTimer = setTimeout(async () => {
                    report(labels.seeking);
                    const result = await readWindow(target);
                    if (id !== checkId || stopped) return;
                    if (result && download.active && target > download.playable) {
                        island = {start: target, ...result};
                        paintDownload();
                    }
                    jump(target, true);
                }, 180);
                return;
            }
            report(labels.unavailable);
            clearTimeout(blockedTimer);
            blockedTimer = setTimeout(() => {
                if (message.textContent === labels.unavailable) report(waitingAt !== null ? labels.waitDownload : '');
            }, 1500);
            update();
            return;
        }
        if (island && !beyond) {
            island = null;
            paintDownload();
        }
        loadedEnd = availableEnd;
        if (waitingAt !== null) {
            waitingAt = null;
            report('');
            seekStream(copying ? String(chosen) : '', target, resumeDownload);
            return;
        }
        if (copying) seekStream(source.value, target, wantsPlayback(), true);
        else {
            pendingSeek = null;
            video.currentTime = target;
            update();
        }
    };
    seek.onchange = () => {
        previewingSeek = false;
        if (duration()) jump(Number(seek.value) / 1000 * duration());
    };
    const cancelPreview = () => {
        if (!previewingSeek) return;
        previewingSeek = false;
        update();
    };
    listen(seek, 'pointercancel', cancelPreview);
    listen(seek, 'blur', cancelPreview);
    const audioMime = {aac:'audio/mp4; codecs="mp4a.40.2"', ac3:'audio/mp4; codecs="ac-3"',
        eac3:'audio/mp4; codecs="ec-3"', opus:'audio/webm; codecs="opus"', mp3:'audio/mpeg'};
    const unsupportedAudio = codec => ['dts', 'truehd'].includes(codec) ||
        (audioMime[codec] && !video.canPlayType(audioMime[codec]));
    const checkAudio = () => {
        const track = info.audio?.find(a => a.index === chosen);
        const converted = copying && track && (encoding || track.transcode);
        currentAudio.textContent = track ? [labels.audio, audioCodec(track, converted),
            converted && '2 ch'].filter(Boolean).join(' · ') : '';
        source.title = currentAudio.textContent;
        const codec = copying && (encoding || track?.transcode) ? 'aac' : track?.codec;
        const profiles = {h264:'avc1.42E01E', hevc:'hvc1.1.6.L93.B0', av1:'av01.0.05M.08', vp9:'vp09.00.10.08'};
        const profile = profiles[encoding ? 'h264' : info.codec];
        const likelyUnsupported = (profile && !video.canPlayType(`video/mp4; codecs="${profile}"`)) ||
            unsupportedAudio(codec);
        warning.textContent = info.missing ? labels.missing : likelyUnsupported ? labels.unsupported : '';
    };
    source.onchange = () => {
        if (source.value === '' && !directAllowed()) return;
        const when = video.error ? lastTime : position();
        if (waitingAt !== null) {
            chosen = Number(source.value);
            return;
        }
        seekStream(source.value, clamp(when), wantsPlayback() || !!video.error);
    };
    const nextEncoding = () => {
        if (download.active || encoding === 'cpu') return '';
        if (!encoding && !triedGPU && (info.transcodeOnDemand || info.gpuCandidate)) return 'gpu';
        return !triedCPU && (info.transcodeOnDemand || info.cpuTranscode) ? 'cpu' : '';
    };
    const encodingLabel = () => encoding === 'gpu' ? labels.gpuTranscode : labels.cpuTranscode;
    const recoverPlayback = ({code, when, resume}) => {
        cancelSeek();
        const decodeFailure = [3, 4].includes(code);
        if (!copying && !tried && info.remux && decodeFailure) {
            tried = true;
            if (!download.active) directFailed = true;
            updateSourceOptions();
            seekStream(String(chosen), clamp(when), resume);
        } else if (copying && (decodeFailure || (encoding === 'gpu' && code === 2)) && nextEncoding()) {
            const next = nextEncoding();
            if (next === 'gpu') triedGPU = true;
            else triedCPU = true;
            seekStream(String(chosen), clamp(when), resume, false, next);
        } else report(info.missing ? labels.missing : labels.failed);
        show();
    };
    const recoverMissingVideo = () => {
        if (!probed || download.active || (copying && !nextEncoding()) ||
                queuedJump !== null || locating ||
                stopped || !root.isConnected || video.error || video.readyState < 2 || video.videoWidth ||
                (!copying && tried)) return false;
        if (info.missing) {
            if (message.textContent !== labels.missing) report(labels.missing);
            return true;
        }
        if (!info.codec || !info.remux) return false;
        // A successful load can still be audio-only when the browser ignores the video codec.
        recoverPlayback({code: 4, when: position(), resume: wantsPlayback()});
        return true;
    };
    listen(video, 'error', () => {
        const code = video.error?.code;
        if (!code || code === 1 || stopped || !root.isConnected) return;
        // A direct error delivered while a selected remux is queued belongs to the old source.
        if (queuedJump !== null || locating) return;
        stopTranscodeFeed?.();
        if (!download.active && labels.localWatch && !download.complete) void observe();
        // Native decoders read ahead. A decode error at the first missing
        // sample must wait for more bytes instead of retrying the same gap.
        if (download.active && Number.isFinite(download.playable) && lastTime >= availableEnd - 2) {
            loadedRevision = download.revision;
            waitDownload(Math.min(lastTime, availableEnd));
            return;
        }
        if ((download.active || download.revision > loadedRevision) && (copying || !info.remux)) {
            waitDownload(lastTime);
            return;
        }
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
            if (recoverMissingVideo()) return;
            applyPendingSeek();
            resumeAfterSeek();
        });
    }
    root.addEventListener('mdcmediainfo', ({detail}) => {
        if (stopped || !root.isConnected || (probed && info.codec)) return;
        if (detail.availability) receiveDownload(detail.availability);
        if (download.active && !detail.codec && !detail.missing) {
            loadedRevision = detail.availability?.revision ?? loadedRevision;
            waitDownload(0);
            return;
        }
        const startPlayback = waitingAt === null ? (wantsPlayback() || !video.readyState) : resumeDownload;
        if (waitingAt !== null && !probed) waitingAt = null;
        probed = true;
        info = detail;
        report('');
        describeVideo();
        const tracks = info.audio || [];
        const preferred = tracks.find(a => a.default) || tracks[0];
        chosen = preferred?.index ?? -1;
        // Audio can fail silently and bad timestamps may not raise a media error.
        if (info.repair_pts || unsupportedAudio(preferred?.codec)) directFailed = true;
        if (info.remux) {
            for (const track of tracks) source.add(new Option(track.label, String(track.index)));
            if (!tracks.length) source.add(new Option(labels.remux, '-1'));
            updateSourceOptions();
        }
        // A probe succeeding does not by itself warrant remuxing a native source.
        if (earlyFailure && !download.active) recoverPlayback(earlyFailure);
        else if (info.remux && !directAllowed()) {
            seekStream(String(chosen), clamp(position()), startPlayback);
        } else if (download.active) {
            report(info.missing ? labels.missing : labels.failed);
        } else if (!direct) {
            video.src = original;
            video.play().catch(show);
            if (info.missing) report(labels.missing);
        } else recoverMissingVideo();
        checkAudio();
        if (info.chapters?.length) {
            const chapter = field(labels.chapters, 'select');
            menu.insertBefore(chapter.parentElement, about);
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
    }, {signal: events.signal});
    root.addEventListener('pointerdown', e => {
          if (!ratePopup.hidden && !rateWrap.contains(e.target)) {
              ratePopup.hidden = true;
              rateButton.setAttribute('aria-expanded', 'false');
          }
          if (!menu.hidden && !menu.contains(e.target) && !settings.contains(e.target)) settings.click();
    });
    video.addEventListener('resize', describeVideo, {signal: events.signal});
    let clearSubtitle = () => {};
    let subtitlesEnabled = () => false;
    let subtitleSnapshot = () => null;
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
        subtitlesEnabled = () => select.value !== '';
        let nativeColor = 'white';
        // Freeze the visible cues before awaiting FFmpeg. The playback clock keeps running.
        subtitleSnapshot = () => {
            if (bitmap.children.length) {
                const layers = [...bitmap.children].map(img => ({
                    img, box: ['left', 'top', 'width', 'height'].map(key => parseFloat(img.style[key]) / 100)
                }));
                return async (ctx, width, height) => {
                    await Promise.all(layers.map(({img}) => img.decode()));
                    for (const {img, box: [x, y, w, h]} of layers)
                        ctx.drawImage(img, x * width, y * height, w * width, h * height);
                };
            }
            const videoPlain = video.classList.contains('mdc-plain-subtitles');
            const frame = video.getBoundingClientRect();
            if (!frame.width || !frame.height) return null;
            const style = getComputedStyle(textOverlay);
            const font = style.fontFamily;
            const size = parseFloat(style.fontSize);
            const lines = [];
            if (overlayTrack) {
                // Use browser line breaks, including wrapping for CJK and multiline SRT.
                const walker = document.createTreeWalker(textOverlay, NodeFilter.SHOW_TEXT);
                const range = document.createRange();
                while (walker.nextNode()) {
                    const node = walker.currentNode;
                    const css = getComputedStyle(node.parentElement);
                    let line;
                    for (let i = 0; i < node.length; i++) {
                        range.setStart(node, i);
                        range.setEnd(node, i + 1);
                        const box = range.getBoundingClientRect();
                        if (!box.height || node.data[i] === '\n') continue;
                        if (!line || line.top !== box.top) {
                            line = {top: box.top, x: box.left - frame.left, y: box.top + box.height / 2 - frame.top,
                                color: css.color, weight: css.fontWeight, italic: css.fontStyle, text: ''};
                            lines.push(line);
                        }
                        line.text += node.data[i];
                    }
                }
            } else {
                // Native WebVTT cue boxes aren't exposed by the browser.
                let bottom = frame.height * .91;
                for (const cue of [...(track?.track.activeCues || [])].reverse()) {
                    const rows = cue.getCueAsHTML().textContent.split('\n');
                    if (!cue.snapToLines && typeof cue.line === 'number')
                        bottom = frame.height * cue.line / 100 + (cue.lineAlign === 'end' ? 0 : rows.length * size * 1.25);
                    for (const text of rows.reverse()) {
                        const x = frame.width * (typeof cue.position === 'number' ? cue.position / 100 : .5);
                        lines.push({text, x, y: bottom - size * .625, color: nativeColor, align: cue.align});
                        bottom -= size * 1.25;
                    }
                }
            }
            if (!lines.length) return null;
            return (ctx, width, height) => {
                ctx.scale(width / frame.width, height / frame.height);
                ctx.textBaseline = 'middle';
                ctx.strokeStyle = 'black';
                ctx.lineWidth = videoPlain ? 3 : 5;
                ctx.lineJoin = 'round';
                for (const line of lines) {
                    ctx.font = (line.italic || 'normal') + ' ' + (line.weight || 'normal') + ' ' + size + 'px ' + font;
                    ctx.textAlign = line.align || 'left';
                    ctx.fillStyle = line.color;
                    ctx.strokeText(line.text, line.x, line.y, frame.width);
                    ctx.fillText(line.text, line.x, line.y, frame.width);
                }
            };
        };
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
        root.addEventListener('mdcsubtitlerevoke', ({detail}) => {
            const removed = new Set(detail);
            labels.subtitleOrder = labels.subtitleOrder.filter(i => !removed.has(i));
            if (select.value !== '' && removed.has(Number(select.value))) {
                autoSelecting = false;
                choose(-1);
            }
            for (const option of [...select.options]) {
                if (option.value !== '' && removed.has(Number(option.value))) option.remove();
            }
        }, {signal: events.signal});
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
            const color = styled && text.match(/::cue\s*\{[^}]*?(?:^|[;{\s])color\s*:\s*([^;}]+)/i)?.[1].trim();
            nativeColor = color && CSS.supports('color', color) ? color : 'white';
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
    const about = element('footer', menu);
    about.className = 'mdc-player-about';
    const aboutLink = element('a', about, 'MDC Player');
    element('span', about, `v${labels.version || ''}`);
    aboutLink.href = 'https://github.com/mvdctop/MDCPlayer';
    aboutLink.target = '_blank';
    aboutLink.rel = 'noopener noreferrer';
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
        const length = duration();
        seek.disabled = !length || (download.active && !availableEnd && !download.ranges?.length);
        if (!previewingSeek) {
            seek.value = length ? position() / length * 1000 : 0;
            seek.style.setProperty('--seek-progress', seek.value / 10 + '%');
        }
        const elapsed = format(position()), total = format(duration());
        if (elapsedText.data !== elapsed) elapsedText.data = elapsed;
        if (durationText.data !== total) durationText.data = total;
        setIcon(mute, isMuted() || !video.volume ? 'volume_off' : 'volume_up');
        const level = isMuted() ? 0 : video.volume;
        if (level !== lastVolume) {
            lastVolume = level;
            volume.value = level;
            volume.style.setProperty('--volume-progress', (Number(volume.value) * 100).toFixed(2) + '%');
        }
    };
    // Only formatted measurements enter the panel or clipboard. Never serialize
    // media URLs, track labels, titles, error objects or the probe response.
    const stats = element('section', root);
    stats.className = 'mdc-player-panel mdc-live-stats';
    stats.hidden = true;
    const heading = element('header', stats);
    heading.className = 'mdc-panel-heading';
    element('strong', heading, labels.stats);
    let statsDrag = null;
    const placeStats = (x, y) => {
        const limitX = root.clientWidth - stats.offsetWidth;
        const limitY = root.clientHeight - stats.offsetHeight;
        stats.style.left = Math.max(0, Math.min(Math.round(x), limitX)) + 'px';
        stats.style.top = Math.max(0, Math.min(Math.round(y), limitY)) + 'px';
    };
    const fitStats = () => {
        if (!stats.hidden) placeStats(stats.offsetLeft, stats.offsetTop);
    };
    const statsLayout = new ResizeObserver(fitStats);
    statsLayout.observe(root);
    statsLayout.observe(stats);
    listen(heading, 'pointerdown', e => {
        if (!e.isPrimary || e.button !== 0 || e.target.closest('button') || statsDrag) return;
        e.preventDefault();
        heading.setPointerCapture(e.pointerId);
        statsDrag = {id: e.pointerId, x: e.clientX - stats.offsetLeft, y: e.clientY - stats.offsetTop};
        heading.classList.add('dragging');
    });
    listen(heading, 'pointermove', e => {
        if (statsDrag?.id === e.pointerId) placeStats(e.clientX - statsDrag.x, e.clientY - statsDrag.y);
    });
    const endStatsDrag = () => {
        if (!statsDrag) return;
        if (heading.hasPointerCapture(statsDrag.id)) heading.releasePointerCapture(statsDrag.id);
        statsDrag = null;
        heading.classList.remove('dragging');
    };
    listen(heading, 'lostpointercapture', endStatsDrag);
    const copyStats = element('button', heading);
    copyStats.className = 'mdc-copy-stats';
    copyStats.type = 'button';
    setIcon(copyStats, 'content_copy');
    const copyCaption = document.createTextNode(labels.copyStats);
    copyStats.append(copyCaption);
    const closeStats = element('button', heading, '×');
    closeStats.setAttribute('aria-label', labels.stats + ' · ' + labels.close);
    const fields = new Map();
    const metrics = ['transfer', 'videoRate', 'fps', 'buffer'];
    for (const key of [...metrics, 'dropped', 'decode', 'status', 'elapsed', 'speed',
                       'stream', 'video', 'display', 'sourceFps', 'audio']) {
        const row = element('div', stats);
        element('span', row, labels[key]);
        let chart;
        if (metrics.includes(key)) {
            chart = element('canvas', row);
            chart.width = 144;
            chart.height = 36;
        }
        const cell = element('b', row);
        const value = key === 'video' ? element('span', cell, '—') : cell;
        if (value === cell) value.textContent = '—';
        const detail = key === 'video' ? element('small', cell) : null;
        if (detail) detail.className = 'mdc-stat-video-color';
        fields.set(key, {value, detail, chart, history: []});
    }
    const downloadRow = element('div', stats);
    downloadRow.hidden = true;
    const downloadTitle = element('span', downloadRow);
    const downloadValue = element('b', downloadRow);
    if (labels.version) {
        const versionLink = aboutLink.cloneNode(true);
        element('span', versionLink, ' v' + labels.version);
        element('footer', stats).append(versionLink);
    }
    const setStat = (key, text, sample) => {
        const {value, chart, history} = fields.get(key);
        if (value.textContent !== text) value.textContent = text;
        if (!chart) return;
        history.push(sample);
        if (history.length > 60) history.shift();
        const ctx = chart.getContext('2d');
        if (!ctx) return;
        ctx.clearRect(0, 0, 144, 36);
        const peak = Math.max(0.01, ...history.filter(Number.isFinite));
        ctx.fillStyle = '#5bdacb';
        history.forEach((n, i) => {
            if (Number.isFinite(n)) ctx.fillRect(144 - (history.length - i) * 2.4, 36, 2, -1 - 34 * n / peak);
        });
    };
    let statsTimer, statsFrame, statsRequest, previousFrame, previousSend, decodeMs, presented;
    const sampleFrame = (_, metadata) => {
        presented = metadata.presentedFrames;
        decodeMs = metadata.processingDuration * 1000;
        statsFrame = video.requestVideoFrameCallback(sampleFrame);
    };
    const resetStats = () => {
        previousFrame = previousSend = decodeMs = presented = undefined;
        statsRequest?.abort();
        statsRequest = null;
    };
    listen(video, 'emptied', resetStats);
    listen(video, 'seeking', () => { previousFrame = undefined; });
    const measureTransfer = async () => {
        if (statsRequest) return;
        if (!copying && labels.remoteDirect) return setStat('transfer', '—');
        const request = statsRequest = new AbortController();
        const timeout = setTimeout(() => request.abort(), 3000);
        try {
            const response = await fetch(original + '?stats', {signal: request.signal, cache: 'no-store'});
            if (!response.ok) throw new Error();
            const {bytes} = await response.json();
            if (request !== statsRequest || !Number.isSafeInteger(bytes)) return;
            const now = performance.now();
            const rate = previousSend && (bytes - previousSend.bytes) / (now - previousSend.now) / 1000;
            setStat('transfer', Number.isFinite(rate) ? rate.toFixed(2) + ' MB/s' : '—', rate);
            previousSend = {bytes, now};
        } catch {
            if (request === statsRequest) {
                previousSend = undefined;
                setStat('transfer', '—');
            }
        } finally {
            clearTimeout(timeout);
            if (request === statsRequest) statsRequest = null;
        }
    };
    const sampleStats = () => {
        void measureTransfer();
        const quality = video.getVideoPlaybackQuality?.();
        const total = quality?.totalVideoFrames, lost = quality?.droppedVideoFrames;
        const frames = presented ?? (total - lost);
        const now = performance.now(), time = video.currentTime;
        const bytes = video.webkitVideoDecodedByteCount;
        const prev = previousFrame;
        const active = !video.seeking && seekLoading.hidden && !video.paused;
        const fps = !active ? 0 : prev && (frames - prev.frames) * 1000 / (now - prev.now);
        // Encoded video bytes per second of media time, independent of playback speed.
        const bitrate = active && prev && time > prev.time && bytes > prev.bytes
            ? (bytes - prev.bytes) * 8 / (time - prev.time) / 1e6 : undefined;
        previousFrame = active ? {frames, now, bytes, time} : undefined;
        setStat('videoRate', bitrate > 0 ? bitrate.toFixed(2) + ' Mb/s' : '—', bitrate);
        setStat('fps', fps >= 0 ? fps.toFixed(1) : '—', fps);
        setStat('dropped', quality ? lost + ' / ' + total + ' (' + (100 * lost / (total || 1)).toFixed(2) + '%)' : '—');
        setStat('decode', active && Number.isFinite(decodeMs) ? decodeMs.toFixed(2) + ' ms' : '—');
        let ahead = 0;
        const ranges = video.buffered;
        for (let i = 0; i < ranges.length; i++) {
            if (ranges.start(i) <= time && time <= ranges.end(i)) ahead = ranges.end(i) - time;
        }
        setStat('buffer', ahead.toFixed(2) + ' s', ahead);
        setStat('status', waitingAt !== null ? labels.waitDownload : video.error ? labels.failed : !seekLoading.hidden || video.seeking ? labels.seeking :
            video.ended ? labels.ended : video.paused ? labels.paused : video.readyState < 3 ? labels.waiting : labels.playing);
        const ms = Math.round(position() * 1000);
        setStat('elapsed', format(Math.floor(ms / 1000)) + '.' + String(ms % 1000).padStart(3, '0'));
        setStat('speed', playbackRate().toFixed(2) + '×');
        const audio = info.audio?.find(t => t.index === chosen);
        const converted = copying && audio && (encoding || audio.transcode);
        setStat('stream', [encoding ? encodingLabel() : copying ? labels.remux : labels.direct, converted && labels.convert,
            copying && !encoding && info.repair_pts && labels.repairPts].filter(Boolean).join(' · '));
        const token = s => /^[a-z0-9_]{1,24}$/i.test(s || '') ? s.toUpperCase() : '';
        const w = video.videoWidth, h = video.videoHeight;
        const scale = Math.min(video.clientWidth / w, video.clientHeight / h);
        setStat('display', w && h ? Math.round(w * scale) + ' × ' + Math.round(h * scale) : '—');
        setStat('video', [videoCodec(), w && h && w + ' × ' + h].filter(Boolean).join(' ') || '—');
        const color = encoding ? 'YUV420P' : [token(info.pixel), token(info.color),
            info.transfer === 'smpte2084' ? 'HDR PQ' : info.transfer === 'arib-std-b67' && 'HDR HLG']
            .filter(Boolean).join(' · ');
        const {detail} = fields.get('video');
        if (detail.textContent !== color) detail.textContent = color;
        setStat('sourceFps', info.fps > 0 ? Number(info.fps).toFixed(3) : '—');
        const hz = converted ? 48000 : Number(audio?.sampleRate);
        const channels = converted ? 2 : Number(audio?.channels);
        setStat('audio', [audioCodec(audio, converted), hz && hz + ' Hz', channels && channels + ' ch']
            .filter(Boolean).join(' · ') || '—');
    };
    const context = element('div', root);
    context.className = 'mdc-player-panel mdc-stream-menu';
    context.hidden = true;
    const toggleStats = () => {
        context.hidden = true;
        stats.hidden = !stats.hidden;
        if (!stopped) root.focus({preventScroll: true});
        if (stats.hidden) {
            endStatsDrag();
            clearInterval(statsTimer);
            if (statsFrame !== undefined) video.cancelVideoFrameCallback(statsFrame);
            resetStats();
            for (const field of fields.values()) field.history.length = 0;
        } else {
            copyCaption.data = labels.copyStats;
            sampleStats();
            fitStats();
            statsFrame = video.requestVideoFrameCallback?.(sampleFrame);
            statsTimer = setInterval(sampleStats, 500);
        }
    };
    closeStats.onclick = toggleStats;
    copyStats.onclick = async () => {
        try {
            await navigator.clipboard.writeText(Array.from(fields, ([key, field]) =>
                labels[key] + '  ' + [field.value.textContent, field.detail?.textContent]
                    .filter(Boolean).join(' ')).join('\n'));
            copyCaption.data = labels.copied;
        } catch {
            copyCaption.data = labels.copyFailed;
        }
        setTimeout(() => { copyCaption.data = labels.copyStats; }, 1500);
    };
    const menuAction = (icon, label, action, parent = context) => {
        const button = element('button', parent);
        button.type = 'button';
        setIcon(element('span', button), icon);
        element('span', button, label);
        button.onclick = action;
        return button;
    };
    const copyNotice = element('span', notices);
    copyNotice.hidden = true;
    copyNotice.setAttribute('role', 'status');
    let noticeTimer;
    const copyAction = action => async () => {
        context.hidden = true;
        try {
            await action();
            copyNotice.textContent = labels.copied;
        } catch {
            copyNotice.textContent = labels.copyFailed;
        }
        clearTimeout(noticeTimer);
        copyNotice.hidden = false;
        noticeTimer = setTimeout(() => { copyNotice.hidden = true; }, 1600);
    };
    const frameBlob = async seconds => {
        const response = await fetch(original + '?screenshot=' + seconds.toFixed(6), {cache: 'no-store'});
        if (!response.ok || response.headers.get('content-type') !== 'image/png') throw new Error();
        return response.blob();
    };
    const composite = async (png, draw) => {
        const image = await createImageBitmap(await png);
        const canvas = document.createElement('canvas');
        canvas.width = image.width;
        canvas.height = image.height;
        const ctx = canvas.getContext('2d');
        try {
            ctx.drawImage(image, 0, 0);
        } finally {
            image.close();
        }
        await draw(ctx, canvas.width, canvas.height);
        return new Promise((resolve, reject) => canvas.toBlob(blob => blob ? resolve(blob) : reject(), 'image/png'));
    };
    const copyFrame = withSubs => copyAction(() => {
        if (!navigator.clipboard?.write || !window.ClipboardItem) throw new Error();
        const seconds = clamp(base + video.currentTime);
        const draw = withSubs && subtitleSnapshot();
        const png = frameBlob(seconds);
        return navigator.clipboard.write([new ClipboardItem({'image/png': draw ? composite(png, draw) : png})]);
    });
    const frameRow = element('div', context);
    frameRow.className = 'mdc-frame-row';
    const menuFrame = menuAction('camera', labels.copyFrame, copyFrame(false), frameRow);
    let updateFrameMenu = () => {};
    if (subtitleLabels.length) {
        const arrow = element('button', frameRow, '›');
        arrow.className = 'mdc-frame-arrow';
        arrow.type = 'button';
        arrow.setAttribute('aria-label', labels.copySubFrame);
        arrow.setAttribute('aria-haspopup', 'true');
        const sub = element('div', frameRow);
        sub.className = 'mdc-player-panel mdc-stream-menu mdc-frame-sub';
        const subFrame = menuAction('camera', labels.copySubFrame, copyFrame(true), sub);
        const hide = () => {
            sub.hidden = true;
            arrow.setAttribute('aria-expanded', 'false');
        };
        const expand = () => {
            if (arrow.hidden || arrow.disabled || context.hidden) return;
            sub.hidden = false;
            arrow.setAttribute('aria-expanded', 'true');
            const bounds = root.getBoundingClientRect();
            const row = frameRow.getBoundingClientRect();
            const w = sub.offsetWidth, h = sub.offsetHeight;
            let x = row.width, y = 0;
            if (row.right + w > bounds.right) {
                if (row.left - w >= bounds.left) x = -w;
                else {
                    x = Math.max(bounds.left - row.left, bounds.right - row.left - w);
                    y = row.bottom + h <= bounds.bottom ? row.height : -h;
                }
            }
            sub.style.left = x + 'px';
            sub.style.top = Math.max(bounds.top - row.top, Math.min(y, bounds.bottom - row.top - h)) + 'px';
        };
        updateFrameMenu = () => {
            hide();
            arrow.hidden = !subtitlesEnabled();
            arrow.disabled = subFrame.disabled = menuFrame.disabled;
        };
        updateFrameMenu();
        listen(frameRow, 'pointerenter', e => { if (e.pointerType !== 'touch') expand(); });
        listen(frameRow, 'pointerleave', e => { if (e.pointerType !== 'touch') hide(); });
        listen(arrow, 'click', expand);
        listen(frameRow, 'keydown', e => {
            if (e.key === 'ArrowRight' && !arrow.hidden) {
                expand();
                subFrame.focus();
            } else if (e.key === 'ArrowLeft' && !sub.hidden) {
                hide();
                menuFrame.focus();
            } else return;
            e.preventDefault();
            e.stopPropagation();
        });
        listen(root, 'mdcsubtitlechange', updateFrameMenu);
    }
    menuAction('clock', labels.copyTime, copyAction(() => {
        const ms = Math.round(position() * 1000);
        const two = n => String(Math.floor(n)).padStart(2, '0');
        const time = [ms / 3600000, ms / 60000 % 60, ms / 1000 % 60].map(two).join(':');
        return navigator.clipboard.writeText(time + '.' + String(ms % 1000).padStart(3, '0'));
    }));
    const menuStats = menuAction('stats', labels.stats, toggleStats);
    element('kbd', menuStats, 'D');
    listen(root, 'contextmenu', e => {
        if (bar.contains(e.target) || e.target.closest('.mdc-video-titlebar')) return;
        e.preventDefault();
        if (!menu.hidden) settings.click();
        menuFrame.disabled = video.readyState < 2 || video.seeking || pendingSeek !== null;
        updateFrameMenu();
        menuStats.setAttribute('aria-pressed', String(!stats.hidden));
        context.hidden = false;
        const rect = root.getBoundingClientRect();
        context.style.left = Math.max(0, Math.min(e.clientX - rect.left, rect.width - context.offsetWidth)) + 'px';
        context.style.top = Math.max(0, Math.min(e.clientY - rect.top, rect.height - context.offsetHeight)) + 'px';
        (menuFrame.disabled ? menuStats : menuFrame).focus({preventScroll: true});
        show();
    });
    listen(document, 'pointerdown', e => { if (!context.contains(e.target)) context.hidden = true; });
    listen(window, 'blur', () => { context.hidden = true; });
    let timer;
    const controlAreas = [bar, stats, context, root.querySelector('.mdc-video-titlebar')].filter(Boolean);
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
    const useNativeControls = () => {
        root.classList.add('mdc-native-player');
        show();
    };
    if (labels.nativeWindow) useNativeControls();
    // Quasar closes the dialog on Esc keyup, so consume both key events when exiting fullscreen.
    let exitingFullscreen = false, closingContext = false;
    const handleEscape = event => {
        if (event.code === 'Escape' && (!context.hidden || closingContext)) {
            event.preventDefault();
            event.stopImmediatePropagation();
            context.hidden = true;
            closingContext = event.type === 'keydown';
            root.focus({preventScroll: true});
            return;
        }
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
        if (source.parentElement.hidden || source.disabled) return;
        const tracks = [...source.options].filter(option => option.value !== '');
        if (tracks.length < 2) return;
        const current = tracks.findIndex(option => option.value === source.value);
        source.value = tracks[(current + 1) % tracks.length].value;
        source.onchange();
    };
    const shortcuts = {
        Space: toggle,
        KeyK: toggle,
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
        KeyD: toggleStats,
        ...(labels.following && {KeyN: () => episode('mdcnext')}),
        ...(labels.previous && {KeyP: () => episode('mdcprevious')}),
    };
    root.addEventListener('keydown', event => {
        if (context.contains(event.target) && ['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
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
                jump((checkingTarget ?? position()) + (event.code === 'ArrowLeft' ? -step : step));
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
        if (!stats.hidden) toggleStats();
        clearTimeout(timer);
        clearTimeout(watchTimer);
        clearTimeout(blockedTimer);
        cancelSeek();
        clearSubtitle();
        clearTimeout(checkTimer);
        stopTranscodeFeed?.();
        events.abort();
        statsLayout.disconnect();
        observer.disconnect();
        video.pause();
        video.removeAttribute('src');
        video.load();
    };
    const observer = new MutationObserver(() => { if (!root.isConnected) cleanup(); });
    observer.observe(document.body, {childList: true, subtree: true});
    listen(root, 'mdcplayerclose', cleanup);
    const downloadInfo = element('span', clockRow);
    downloadInfo.className = 'mdc-download-info';
    const playableLabel = element('span', downloadInfo, labels.playable + ' ');
    playableLabel.className = 'mdc-playable-label';
    const playableTime = element('span', downloadInfo);
    downloadInfo.hidden = true;
    let blockedTimer;
    let previousRanges;
    const paintRanges = () => {
        const total = duration();
        const indexed = download.active && Number.isFinite(download.playable);
        const ranges = indexed ? [[0, download.playable], ...(download.ranges || [])] : [];
        if (indexed && island) ranges.push([island.start, island.end]);
        if (!indexed) {
            const buffered = video.buffered;
            for (let i = 0; i < buffered.length; i++)
                ranges.push([base + buffered.start(i), base + buffered.end(i)]);
        }
        const signature = [indexed, total, ...ranges].join('|');
        if (signature === previousRanges) return;
        previousRanges = signature;
        const merged = [];
        for (const [start, end] of ranges.sort((a, b) => a[0] - b[0])) {
            if (!(end > start) || !total) continue;
            const last = merged[merged.length - 1];
            if (last && start <= last[1]) last[1] = Math.max(last[1], end);
            else merged.push([start, end]);
        }
        // Describe only availability here; CSS paints the played layer above it.
        const pct = t => Math.max(0, Math.min(100, t * 100 / total)).toFixed(3) + '%';
        const empty = 'var(--mdc-unbuffered)';
        const stops = [empty + ' 0%'];
        for (const [start, end] of merged) {
            const a = pct(start), b = pct(end);
            if (a !== b) stops.push(empty + ' ' + a, 'var(--mdc-buffered) ' + a + ' ' + b, empty + ' ' + b);
        }
        stops.push(empty + ' 100%');
        seek.style.setProperty('--range-track', 'linear-gradient(to right,' + stops.join(',') + ')');
    };
    const paintDownload = () => {
        if (!download.active) return;
        // Native MP4 buffering can include preallocated zeroes, or stop well
        // before the on-disk boundary. Prefer the indexed estimate when present.
        const indexed = Number.isFinite(download.playable);
        if (indexed) {
            if (island && download.playable >= island.end) island = null;
            availableEnd = island?.end ?? download.playable;
            paintRanges();
        } else {
            previousRanges = null;
            seek.style.removeProperty('--range-track');
            const ranges = video.buffered;
            for (let i = 0; i < ranges.length; i++) {
                if (base + ranges.start(i) <= availableEnd + .25)
                    availableEnd = Math.max(availableEnd, base + ranges.end(i));
            }
        }
        const ratio = duration() ? Math.min(100, 100 * availableEnd / duration()) : 0;
        seek.style.setProperty('--available-end', ratio.toFixed(2) + '%');
        const state = download.stalled ? labels.stalled : labels.downloading;
        const speed = download.speed == null ? '' : ' · ' + (download.speed / 1e6).toFixed(2) + ' MB/s';
        const caption = format(availableEnd);
        const until = labels.playable + (indexed ? ' ≈ ' : ' ') + caption +
            (!island && download.scanning ? '…' : '');
        const mb = n => (n / 1e6).toFixed(1) + ' MB';
        const amount = download.downloaded == null ? '' : ' · ' + mb(download.downloaded);
        if (playableTime.textContent !== caption || downloadTitle.textContent !== state || downloadValue.textContent !== until + amount + speed) {
            playableTime.textContent = caption;
            downloadInfo.title = state + speed + ' · ' + until;
            downloadTitle.textContent = state;
            downloadValue.textContent = until + amount + speed;
        }
    };
    const waitDownload = when => {
        if (waitingAt !== null) return;
        resumeDownload = playAfterSeek ?? true;
        waitingAt = Math.max(0, when);
        cancelSeek();
        video.pause();
        report(labels.waitDownload);
        update();
        continueDownload();
    };
    const continueDownload = () => {
        if (waitingAt === null || !resumeDownload || probing || stopped) return;
        if (!probed) {
            if (download.ready !== false && (download.complete || performance.now() - lastProbe > 4500)
                    && download.revision !== loadedRevision) {
                loadedRevision = download.revision;
                root.dispatchEvent(new CustomEvent('mdcprobe'));
            }
            return;
        }
        if (island && waitingAt >= island.end - 1 && island.more) return;
        const extended = island && island.end > loadedEnd && island.end > waitingAt + 1;
        if ((!extended && download.revision === loadedRevision) || download.ready === false) return;
        loadedEnd = availableEnd;
        const when = waitingAt;
        waitingAt = null;
        loadedRevision = download.revision;
        report('');
        seekStream(info.remux ? String(chosen) : '', when, true);
    };
    const receiveDownload = state => {
        if (state.revision < download.revision || stopped || (download.complete && !state.complete)) return;
        const changed = download.active !== state.active;
        if (state.revision !== download.revision && probed && !info.codec && !info.missing) {
            probed = false;
            earlyFailure = null;
            waitDownload(0);
        }
        download = state;
        if (!Number.isFinite(state.playable)) island = null;
        downloadInfo.hidden = downloadRow.hidden = !state.active;
        downloadRow.classList.toggle('mdc-stalled', !!state.stalled);
        updateSourceOptions();
        if (state.active) {
            paintDownload();
            void extendWindow();
            if (changed && probed && (!copying || encoding) && info.remux && waitingAt === null) {
                seekStream(String(chosen), clamp(position()), wantsPlayback());
            } else if (changed && (video.ended || video.error)) waitDownload(lastTime);
        } else if (changed) {
            seek.style.removeProperty('--available-end');
            previousRanges = null;
            paintRanges();
        }
        continueDownload();
    };
    const observe = async () => {
        if (stopped || watching || download.complete) return;
        watching = true;
        clearTimeout(watchTimer);
        try {
            const playbackPriority = observations % 4 !== 3 && (waitingAt !== null ||
                (!video.paused && !video.ended && video.readyState < video.HAVE_FUTURE_DATA));
            const query = playbackPriority ? '?availability=playback' : '?availability';
            const response = await fetch(original + query, {signal: events.signal, cache: 'no-store'});
            if (response.status === 410) {
                download.complete = true;
                video.pause();
                report(labels.failed);
                return;
            }
            if (response.ok && !stopped) receiveDownload(await response.json());
        } catch { /* A transient disconnect shouldn't interrupt buffered playback. */ }
        finally {
            watching = false;
            observations++;
            const interval = download.active ? (download.stalled ? 5000 : 1000) : [1000, 2000, 7000][observations];
            if (!stopped && !download.complete && interval) watchTimer = setTimeout(observe, interval);
        }
    };
    const refreshTrack = () => {
        if (download.active) paintDownload();
        else paintRanges();
    };
    for (const event of ['progress', 'durationchange', 'loadedmetadata', 'emptied', 'seeked'])
        listen(video, event, refreshTrack);
    if (labels.localWatch) {
        watchTimer = setTimeout(observe, 1000);

        listen(video, 'timeupdate', () => {
            if (download.active && Number.isFinite(download.playable) && (!island || island.more) && !video.paused &&
                waitingAt === null && !video.seeking && !switchingSource && playAfterSeek === null &&
                position() >= availableEnd - Math.max(.85, video.playbackRate * .5)) {
                loadedRevision = download.revision;
                waitDownload(Math.min(position(), availableEnd));
            }
        });
        listen(video, 'ended', () => {
            if (island && !island.more && position() >= island.end - .25) return;
            if (download.active && !download.temporary && info.duration &&
                    base + video.currentTime >= info.duration - .15 && !labels.variableDuration &&
                    download.revision === loadedRevision) {
                // An in-flight poll may still carry an older active state.
                waitingAt = null;
                report('');
                receiveDownload({active: false, revision: loadedRevision, complete: true});
                clearTimeout(watchTimer);
            } else if (download.active || download.revision > loadedRevision) waitDownload(base + video.currentTime);
            else if (!download.complete) void observe();
        });
        listen(video, 'waiting', () => {
            if (download.active && !video.ended && !video.seeking && !switchingSource && playAfterSeek === null &&
                availableEnd > 0 && position() >= availableEnd - .25 && !video.paused &&
                video.networkState !== video.NETWORK_LOADING) waitDownload(position());
        });
    }
    listen(root, 'mdcprobe', async () => {
        if (probing) return;
        probing = true;
        lastProbe = performance.now();
        let detail = {};
        try {
            const response = await fetch(original + '?probe', {signal: events.signal});
            if (response.ok) detail = await response.json();
        } catch { /* Native playback remains available. */ }
        probing = false;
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
