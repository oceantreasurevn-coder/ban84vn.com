(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const film = $('film'), player = $('player'), root = document.documentElement;
  const cover = $('cover'), play = $('play'), sound = $('sound'), captions = $('captions');
  const seek = $('seek'), fill = $('fill'), clock = $('clock'), buffer = $('buffer');
  const shots = [...document.querySelectorAll('[data-jump]')];
  const cues = [...document.querySelectorAll('[data-cue]')];
  const cuts = shots.map(b => Number(b.dataset.jump));
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const motion = typeof film.requestVideoFrameCallback === 'function';
  let active = -1, lastClock = '', lastTime = NaN, frame = null, buffering = null, played = false, scrubbing = false;
  const duration = () => Number.isFinite(film.duration) ? film.duration : 24;
  const stamp = value => {
    const s = Math.max(0, Math.floor(value));
    return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
  };
  function paint(t) {
    if (!Number.isFinite(t)) return;
    const percent = Math.min(1, Math.max(0, t / duration()));
    if (t !== lastTime) {
      fill.style.transform = 'scaleX(' + percent + ')';
      if (!scrubbing) seek.value = String(t);
      lastTime = t;
    }
    const label = stamp(t) + ' / ' + stamp(duration());
    if (lastClock !== label) {
      clock.textContent = label; seek.setAttribute('aria-valuetext', label); lastClock = label;
    }
    let i = cuts.length - 1;
    while (i > 0 && t + .001 < cuts[i]) i--;
    if (active !== i) {
      active = i; root.dataset.scene = String(i);
      shots.forEach((b,j) => j === i ? b.setAttribute('aria-current','true') : b.removeAttribute('aria-current'));
      cues.forEach((b,j) => {
        b.classList.toggle('is-on', j === i);
        if (j === i) b.removeAttribute('aria-hidden'); else b.setAttribute('aria-hidden','true');
      });
    }
    // The dial's needle settles and the 70% resolves after the chapter boundary.
    const resolved = t >= 19.55;
    if ($('reveal').hidden === resolved) {
      $('reveal').hidden = !resolved; $('outcome').hidden = resolved;
    }
  }
  function cancelFrame() {
    if (frame !== null && motion) film.cancelVideoFrameCallback(frame);
    frame = null;
  }
  function watch() {
    if (!motion || frame !== null || film.paused || document.hidden) return;
    frame = film.requestVideoFrameCallback((_, metadata) => {
      frame = null;
      if (!film.seeking && !scrubbing) paint(metadata.mediaTime);
      watch();
    });
  }
  function clearBuffer() { clearTimeout(buffering); buffer.hidden = true; }
  function markPlayback() {
    const playing = !film.paused && !film.ended;
    player.classList.toggle('is-playing', playing);
    play.setAttribute('aria-label', film.ended ? 'Phát lại' : playing ? 'Tạm dừng' : 'Phát phim');
  }
  function tryPlay() {
    if (film.ended) { film.currentTime = 0; paint(0); }
    film.play().catch(() => {
      if (film.error) return;
      if (!played) { cover.hidden = true; film.controls = true; film.focus(); }
    });
  }
  function toggle() { if (film.paused || film.ended) tryPlay(); else film.pause(); }
  function prepare() {
    seek.max = String(duration()); seek.disabled = false;
    shots.forEach(b => { b.disabled = false; });
    paint(film.currentTime);
  }
  function muteState() {
    const muted = film.muted || film.volume === 0;
    sound.classList.toggle('is-muted', muted);
    sound.setAttribute('aria-label', muted ? 'Bật âm thanh' : 'Tắt âm thanh');
  }
  film.addEventListener('loadedmetadata', prepare);
  film.addEventListener('play', () => {
    const wasOnCover = document.activeElement === cover;
    played = true; cover.hidden = true; film.controls = false;
    if (wasOnCover) play.focus({preventScroll:true});
    markPlayback(); watch();
  });
  film.addEventListener('playing', () => { clearBuffer(); watch(); });
  film.addEventListener('waiting', () => {
    clearBuffer(); buffering = setTimeout(() => { if (!film.paused && !film.ended) buffer.hidden = false; }, 320);
  });
  for (const type of ['pause','ended']) film.addEventListener(type, () => {
    cancelFrame(); clearBuffer(); markPlayback();
    if (!scrubbing) paint(film.ended ? duration() : film.currentTime);
  });
  film.addEventListener('timeupdate', () => {
    if ((!motion || film.paused || document.hidden) && !film.seeking && !scrubbing) paint(film.currentTime);
  });
  film.addEventListener('seeked', () => {
    if (!scrubbing) paint(film.currentTime);
    if (film.paused || film.readyState >= 3) clearBuffer();
    watch();
  });
  film.addEventListener('volumechange', muteState);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) cancelFrame();
    else { paint(film.currentTime); watch(); }
  });
  const fallback = () => {
    clearBuffer(); cancelFrame(); markPlayback(); cover.hidden = true; $('controls').hidden = true;
    film.controls = true; $('problem').hidden = false; shots.forEach(b => {b.disabled = true;});
  };
  film.addEventListener('error', fallback);
  film.querySelector('source').addEventListener('error', fallback);
  play.addEventListener('click', toggle);
  cover.addEventListener('click', tryPlay);
  film.addEventListener('click', () => { if (!film.controls && played) toggle(); });
  sound.addEventListener('click', () => {
    if (film.volume === 0) { film.volume = .75; film.muted = false; }
    else film.muted = !film.muted;
    muteState();
  });
  captions.hidden = !film.textTracks?.length;
  captions.addEventListener('click', () => {
    const track = film.textTracks[0];
    if (!track) return;
    const enable = track.mode !== 'showing';
    track.mode = enable ? 'showing' : 'hidden';
    captions.setAttribute('aria-pressed', String(enable));
  });
  seek.addEventListener('pointerdown', () => { scrubbing = true; });
  seek.addEventListener('input', () => {
    film.currentTime = Number(seek.value);
    paint(Number(seek.value));
  });
  const endScrub = () => {
    if (!scrubbing) return;
    scrubbing = false;
    if (!film.seeking) paint(film.currentTime);
  };
  window.addEventListener('pointerup', endScrub);
  window.addEventListener('pointercancel', endScrub);
  seek.addEventListener('change', endScrub);
  shots.forEach((button, i) => button.addEventListener('click', () => {
    film.currentTime = cuts[i]; paint(cuts[i]);
    const rect = player.getBoundingClientRect();
    if (rect.top < -36 || rect.bottom > innerHeight + 45) {
      player.scrollIntoView({block:'center',behavior:reduced.matches ? 'auto' : 'smooth'});
    }
    tryPlay();
  }));
  if (!film.error) {
    film.controls = false; $('controls').hidden = false; cover.hidden = false;
    if (film.readyState >= 1) prepare(); else paint(0);
    muteState();
  } else fallback();
})();
