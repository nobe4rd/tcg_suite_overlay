// Shared helpers for the OBS overlays (loaded before each overlay's own script).
(function () {
    var SERVER = 'http://127.0.0.1:8000';

    var OV = {
        SERVER: SERVER,

        // "#0072ff" or "#07f" -> "0,114,255" (for rgba(var(--acc), .3)); bad input -> fallback
        rgb: function (hex, fallback) {
            var m = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(String(hex || '').trim());
            if (!m) return fallback;
            var h = m[1];
            if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
            return parseInt(h.slice(0, 2), 16) + ',' + parseInt(h.slice(2, 4), 16) + ',' + parseInt(h.slice(4, 6), 16);
        },

        // Only plain web URLs are used for images
        safeUrl: function (u) { return /^https?:\/\//i.test(String(u || '')) ? String(u) : ''; },

        data: async function () {
            var r = await fetch(SERVER + '/stream_data.json?nocache=' + Date.now());
            if (!r.ok) throw new Error('HTTP ' + r.status);
            return r.json();
        },

        // Calls fn(data) every `ms`, never overlapping, ignoring errors (server may be restarting)
        poll: function (fn, ms) {
            var busy = false;
            async function tick() {
                if (busy) return;
                busy = true;
                try { await fn(await OV.data()); } catch (e) { /* keep polling */ }
                busy = false;
            }
            tick();
            return setInterval(tick, ms);
        },

        // Shrinks el's font until its text fits the box CSS gave it (max-height / width), down to `min` px.
        fit: function (el, max, min) {
            if (!el) return;
            var size = max;
            el.style.fontSize = size + 'px';
            while (size > min && (el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1)) {
                size -= 1;
                el.style.fontSize = size + 'px';
            }
        },

        // Runs fn again once web fonts are loaded (text widths change when the font arrives)
        onFonts: function (fn) {
            if (document.fonts && document.fonts.ready) document.fonts.ready.then(fn);
        }
    };

    window.OV = OV;
})();
