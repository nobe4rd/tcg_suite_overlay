// Optional UI test for the four OBS overlays: loads each real page in jsdom, feeds it
// stream_data.json the way server.py would, and checks what it draws.
//   npm install jsdom
//   node tests/overlays_ui_test.js
const { JSDOM } = require('jsdom');
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const wait = ms => new Promise(r => setTimeout(r, ms));
let failed = 0;
const t = (name, cond) => { if (!cond) failed++; console.log((cond ? 'PASS' : 'FAIL') + '  ' + name); };

async function open(file, store) {
    const errs = [];
    // Inline the shared script and drop the stylesheet link, so no resource loading (or network) is needed
    // and this works with any jsdom version.
    let html = fs.readFileSync(path.join(ROOT, file), 'utf8');
    html = html.replace('<script src="overlay.js"></script>', '<script>' + fs.readFileSync(path.join(ROOT, 'overlay.js'), 'utf8') + '</script>')
               .replace(/<link rel="stylesheet"[^>]*>/, '');
    const dom = new JSDOM(html, {
        runScripts: 'dangerously', pretendToBeVisual: true, url: 'http://127.0.0.1:8000/' + file,
        beforeParse(w) {
            w.fetch = async () => ({ ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(store.data)) });
            // images "load" unless the url contains "bad"
            w.Image = class {
                set src(v) { this._s = v; setTimeout(() => (String(v).includes('bad') ? this.onerror && this.onerror() : this.onload && this.onload()), 0); }
                get src() { return this._s; }
            };
            w.addEventListener('error', e => errs.push(e.message));
        }
    });
    await wait(250);
    return { w: dom.window, d: dom.window.document, errs, close: () => dom.window.close() };
}

const base = () => ({
    ts: 1, round: 'Swiss Round 4',
    p1: { name: 'Ann Archer', score: '2', prizes: 4, pen: 1, rec: '3-1-0' },
    p2: { name: 'Bo Brooks', score: '0', prizes: 6, pen: 0, rec: '2-2-0' },
    p1_color: '#00ff88', p2_color: '#ff00aa', bg_strength: 'bold',
    p1_bg: { type: 'card', url: 'https://img.example/a/high.jpg', name: 'Pikachu' },
    p2_bg: { type: 'sprite', url: 'https://img.example/25.png', name: 'Pikachu' },
    standings: [{ name: 'Cy', pts: 1, record: '0-0-1' }, { name: 'Ann Archer', pts: 9, record: '3-1-0' }, { name: 'Bo Brooks', pts: 6, record: '2-2-0' },
                { name: 'Dee', pts: 3, record: '1-2-0' }, { name: '<b>Eve</b>', pts: 0, record: '0-3-0' }],
    p1_caster: { name: 'Casey', handle: '@casey ' }, p2_caster: { name: 'Jordan', handle: '' },
    caster_event: { action: 'hide', ts: 1 }, card_event: { slot: 'p1', url: '', ts: 1 }
});

(async () => {
    // ------------------------------------------------------------ scoreboard
    {
        const store = { data: base() };
        const { d, errs, close } = await open('scoreboard.html', store);
        const txt = id => d.getElementById(id).textContent;
        t('scoreboard: no script errors', errs.length === 0);
        t('scoreboard: names, records, scores', txt('p1_name') === 'Ann Archer' && txt('p2_name') === 'Bo Brooks' && txt('p1_rec') === '3-1-0' && txt('p2_score') === '0' && txt('p1_score') === '2');
        t('scoreboard: round label', txt('round_info') === 'Swiss Round 4');
        const balls = [...d.querySelectorAll('#p1_ball_container .ball')].map(b => b.classList.contains('penalty') ? 'P' : b.classList.contains('taken') ? 'T' : 'o').join('');
        t('scoreboard: penalty first, taken prizes last (P ooo TT)', balls === 'PoooTT');
        t('scoreboard: P2 track is mirrored', d.getElementById('p2_ball_container').classList.contains('rev') && d.querySelectorAll('#p2_ball_container .ball.taken').length === 0);
        t('scoreboard: accent colors applied from settings', d.getElementById('side_p1').style.getPropertyValue('--acc') === '0,255,136' && d.getElementById('side_p2').style.getPropertyValue('--acc') === '255,0,170');
        t('scoreboard: backdrop strength', d.getElementById('board').dataset.strength === 'bold');
        t('scoreboard: card-art backdrop on P1', d.getElementById('art_p1').classList.contains('on') && d.getElementById('art_p1').style.backgroundImage.includes('a/high.jpg'));
        t('scoreboard: sprite backdrop on P2', d.getElementById('sprite_p2').classList.contains('on') && d.getElementById('sprite_p2').src === 'https://img.example/25.png');

        // update: unsafe + broken backdrops are ignored, score bumps, hostile name stays text
        store.data = base(); store.data.ts = 2;
        store.data.p1.score = '3'; store.data.p1.name = '<img src=x onerror=alert(1)>';
        store.data.p1_bg = { type: 'card', url: 'javascript:alert(1)' };
        store.data.p2_bg = { type: 'sprite', url: 'https://img.example/bad.png' };
        store.data.bg_strength = 'nonsense';
        await wait(800);
        t('scoreboard: unsafe/broken backdrop falls back to plain accent', !d.getElementById('art_p1').classList.contains('on') && !d.getElementById('sprite_p2').classList.contains('on'));
        t('scoreboard: score change animates', d.getElementById('p1_score').classList.contains('bump') && txt('p1_score') === '3');
        t('scoreboard: HTML in a name is shown as text', d.querySelectorAll('#p1_name img').length === 0 && txt('p1_name').startsWith('<img'));
        t('scoreboard: unknown strength falls back to medium', d.getElementById('board').dataset.strength === 'medium');

        // no backdrop keys at all (an old stream_data.json) still renders
        store.data = base(); store.data.ts = 3; delete store.data.p1_bg; delete store.data.p2_bg; delete store.data.p1_color; delete store.data.bg_strength;
        await wait(800);
        t('scoreboard: works without backdrop/color keys', errs.length === 0 && d.getElementById('side_p1').style.getPropertyValue('--acc') === '0,114,255' && !d.getElementById('art_p1').classList.contains('on'));
        close();
    }

    // ------------------------------------------------------------ card viewer
    {
        const store = { data: base() };
        const { d, errs, close } = await open('card-viewer.html', store);
        const s1 = d.getElementById('slot-p1'), s2 = d.getElementById('slot-p2');
        store.data.card_event = { slot: 'p1', url: 'https://img.example/a/high.jpg', name: 'Pikachu ex', duration: 0, ts: 10 };
        await wait(700);
        t('cards: P1 card shown with image', s1.classList.contains('active') && s1.querySelector('.frame img').src === 'https://img.example/a/high.jpg');
        t('cards: name tag', s1.querySelector('.tag span').textContent === 'Pikachu ex');
        t('cards: glow uses the player accent', s1.style.getPropertyValue('--acc') === '0,255,136');
        store.data.card_event = { slot: 'p2', url: 'https://img.example/b/high.jpg', duration: 0, ts: 11 };
        await wait(700);
        t('cards: P2 slot independent, no tag without a name', s2.classList.contains('active') && !s2.querySelector('.tag') && s1.classList.contains('active'));
        store.data.card_event = { slot: 'p1', url: '', ts: 12 };
        await wait(1500);
        t('cards: hide clears the slot', !s1.classList.contains('active') && s1.innerHTML === '');
        store.data.card_event = { slot: 'p1', url: 'javascript:alert(1)', ts: 13 };
        await wait(700);
        t('cards: non-web URLs are ignored', !s1.classList.contains('active'));
        store.data.card_event = { slot: 'p1', url: 'https://img.example/c.jpg', name: '<img src=x>', duration: 400, ts: 14 };
        await wait(700);
        t('cards: HTML in a card name is shown as text', s1.querySelectorAll('.tag img').length === 0 && s1.querySelector('.tag span').textContent === '<img src=x>');
        await wait(1800);
        t('cards: auto-hide timer fades the card out', !s1.classList.contains('active'));
        t('cards: no script errors', errs.length === 0);
        close();
    }

    // ------------------------------------------------------------ casters
    {
        const store = { data: base() };
        const { d, errs, close } = await open('caster-overlay.html', store);
        const wrap = d.getElementById('caster-wrapper');
        t('casters: names and trimmed handles', d.getElementById('disp_c1_name').textContent === 'Casey' && d.getElementById('disp_c1_handle').textContent === '@casey' && d.getElementById('disp_c2_handle').textContent === '');
        t('casters: hidden to start', !wrap.classList.contains('active'));
        store.data.caster_event = { action: 'show', ts: 5 };
        await wait(800);
        t('casters: show slides plates in', wrap.classList.contains('active'));
        store.data.caster_event = { action: 'hide', ts: 6 };
        await wait(800);
        t('casters: hide slides them out', !wrap.classList.contains('active'));
        t('casters: no script errors', errs.length === 0);
        close();
    }

    // ------------------------------------------------------------ standings
    {
        const store = { data: base() };
        const { d, errs, close } = await open('standings-display.html', store);
        const rows = [...d.querySelectorAll('#standings-list .row')];
        t('standings: one row per player, sorted by points', rows.length === 5 && rows[0].querySelector('.nm').textContent === 'Ann Archer' && rows[1].querySelector('.nm').textContent === 'Bo Brooks');
        t('standings: medals for the top three', ['r1', 'r2', 'r3'].every((c, i) => rows[i].querySelector('.rank span').className === c) && rows[3].querySelector('.rank span').className === '');
        t('standings: players on stream highlighted in their accent', rows[0].classList.contains('live') && rows[0].style.getPropertyValue('--acc') === '0,255,136' && rows[1].classList.contains('live') && !rows[2].classList.contains('live'));
        t('standings: HTML in a name is shown as text', d.querySelectorAll('#standings-list b').length === 0 && rows[4].querySelector('.nm').textContent === '<b>Eve</b>');
        t('standings: round label', d.getElementById('round_lbl').textContent === 'Swiss Round 4');
        store.data.ts = 2; store.data.p1.name = 'Cy';
        await wait(1500);
        const again = [...d.querySelectorAll('#standings-list .row')];
        t('standings: highlight follows the scoreboard', again.find(r => r.querySelector('.nm').textContent === 'Cy').classList.contains('live') && !again[0].classList.contains('live'));
        t('standings: no script errors', errs.length === 0);
        close();
    }

    console.log(failed ? `\n${failed} FAILED` : '\nall overlay checks passed');
    process.exit(failed ? 1 : 0);
})();
