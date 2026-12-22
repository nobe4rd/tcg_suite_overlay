// Optional UI test for control.html: runs the real page in jsdom against an
// in-memory fake of server.py. Not needed to run the suite.
//   npm install jsdom      (once, anywhere on your NODE_PATH or in this repo)
//   node tests/control_ui_test.js
const { JSDOM } = require('jsdom');
const fs = require('fs');
const html = fs.readFileSync(require('path').join(__dirname, '..', 'control.html'), 'utf8');

// In-memory fake of server.py + card index
let store = { p1:{name:'Player 1',score:'0',prizes:6,pen:0,rec:'0-0-0'}, p2:{name:'Player 2',score:'0',prizes:6,pen:0,rec:'0-0-0'},
  round:'R1', ts:1, standings:[{name:'Ann',pts:3,record:'1-0-0'},{name:'Bo',pts:0,record:'0-1-0'},{name:'Cy',pts:1,record:'0-0-1'}],
  p1_color:'#0072ff', p2_color:'#e3350d' };
const index = { generated:'2026-12-20T00:00:00+00:00', sets:{a:3}, rarities:[{name:'Common',count:2},{name:'Special illustration rare',count:1}],
  cards:[ {id:'a-1',name:'Pidgey',rarity:'Common',key:'k1',date:'2025-01-01',image:'https://i/a-1',setName:'A',num:'1'},
          {id:'a-2',name:'Pidgey',rarity:'Common',key:'k1',date:'2026-01-01',image:'https://i/a-2',setName:'B',num:'2',dex:25},
          {id:'a-3',name:'Pidgey',rarity:'Special illustration rare',key:'k1',date:'2026-01-01',image:'https://i/a-3',setName:'B',num:'3'} ] };
const posts = [];
const fakeFetch = async (url, opts={}) => {
  const u = String(url).split('?')[0];
  const ok = (obj, status=200) => ({ ok: status<400, status, json: async()=>JSON.parse(JSON.stringify(obj)) });
  if (u.endsWith('/stream_data.json')) return ok(store);
  if (u.endsWith('/update-data')) { store = JSON.parse(opts.body); posts.push(store); return ok({}); }
  if (u.endsWith('/card_index.json')) return ok(index);
  if (u.endsWith('/index-status')) return ok({state:'ready',generated:index.generated});
  if (u.endsWith('/refresh-index')) return ok({}, 202);
  return ok({}, 404);
};

(async () => {
  const dom = new JSDOM(html, { runScripts:'dangerously', url:'http://127.0.0.1:8000/control.html',
    beforeParse(w){ w.fetch = fakeFetch; w.confirm = ()=>true; w.history.replaceState = ()=>{}; } });
  const w = dom.window, d = w.document;
  const wait = ms => new Promise(r=>setTimeout(r,ms));
  const errs = []; w.addEventListener('error', e => errs.push(e.message));
  await wait(200);   // onload -> init

  const t = (name, cond) => console.log((cond?'PASS':'FAIL') + '  ' + name);
  t('page loads without script errors', errs.length===0);
  t('connection indicator ok', d.getElementById('conn').textContent.includes('connected'));
  t('player dropdown lists standings + custom', d.getElementById('pl_left_sel').options.length === 5);
  t('round label loaded', d.getElementById('round_label').value === 'R1');
  t('rarity chips rendered', d.querySelectorAll('#rarityChips .chip').length === 2);

  // Players tab: Ann left, Cy right
  d.getElementById('pl_left_sel').value = '0'; w.onPlayerPick('left');
  d.getElementById('pl_right_sel').value = '2'; w.onPlayerPick('right');
  t('record info shown', d.getElementById('pl_left_info').textContent.includes('1-0-0'));
  d.getElementById('p1_score').value = '1';   // stale score should be reset
  await w.setPlayers(); await wait(50);
  t('p1 = Ann with record', store.p1.name==='Ann' && store.p1.rec==='1-0-0');
  t('p2 = Cy with record', store.p2.name==='Cy' && store.p2.rec==='0-0-1');
  t('fresh match resets score/prizes', store.p1.score==='0' && store.p1.prizes===6 && store.p2.pen===0);
  t('ts bumped so scoreboard redraws', store.ts > 1);
  t('Match tab labels follow', d.getElementById('lbl_p1').textContent==='Ann' && d.getElementById('rec_p2').textContent==='0-0-1');

  // same player on both sides is rejected
  const before = posts.length;
  d.getElementById('pl_right_sel').value = '0';
  await w.setPlayers(); await wait(20);
  t('same player on both sides rejected', posts.length === before);

  // custom player
  d.getElementById('pl_right_sel').value = 'custom'; w.onPlayerPick('right');
  d.getElementById('pl_right_name').value = 'Guest'; d.getElementById('pl_right_rec').value = '';
  await w.setPlayers(); await wait(50);
  t('custom player works, default record', store.p2.name==='Guest' && store.p2.rec==='0-0-0');

  // Match tab update + swap
  d.getElementById('p1_score').value = '2'; d.getElementById('p2_prizes').value = '4';
  await w.broadcast(); await wait(30);
  t('scoreboard update keeps names/records', store.p1.name==='Ann' && store.p1.score==='2' && store.p2.prizes===4 && store.p2.name==='Guest');
  await w.swapSides(); await wait(30);
  t('swap moves whole player (name, score)', store.p1.name==='Guest' && store.p2.name==='Ann' && store.p2.score==='2');

  // Standings sync refreshes roster
  w.addStanding('Dee', 2, 0, 1);
  await w.syncStandings(); await wait(30);
  t('standings saved with math (7 pts, 2-0-1)', store.standings.find(p=>p.name==='Dee').pts===7 && store.standings.find(p=>p.name==='Dee').record==='2-0-1');
  t('roster refreshed after sync', [...d.getElementById('pl_left_sel').options].some(o=>o.text.startsWith('Dee')));

  // Casters
  d.getElementById('c1_name').value = 'Cas'; await w.casterEvent('show'); await wait(30);
  t('caster show event + names', store.caster_event.action==='show' && store.p1_caster.name==='Cas');

  // Cards: search dedupes to newest, rarity toggle, push payload
  d.getElementById('search').value = 'pidg'; w.search();
  t('search: reprint collapsed to newest, SIR hidden', d.querySelectorAll('#results .card-item').length===1 && d.querySelector('#results img').src.includes('a-2'));
  d.querySelectorAll('#rarityChips .chip')[1].click(); await wait(30);
  t('toggle SIR shows second art', d.querySelectorAll('#results .card-item').length===2);
  t('rarity choice saved', Array.isArray(store.rarity_enabled) && store.rarity_enabled.includes('special illustration rare'));
  d.querySelector('#results img').click();
  d.getElementById('fade_timer').value = '15000';
  await w.pushCard(); await wait(30);
  t('card_event carries the card name', store.card_event.name === 'Pidgey');
  t('card_event payload', store.card_event.url==='https://i/a-2/high.jpg' && store.card_event.duration===15000 && store.card_event.slot==='p1');

  // Name backdrops
  w.setSeg('bg_side', 'p2'); w.setSeg('bg_type', 'sprite');
  await w.setBackdrop(); await wait(30);
  t('sprite backdrop saved for P2', store.p2_bg && store.p2_bg.type === 'sprite' && store.p2_bg.url.endsWith('/official-artwork/25.png') && store.p2_bg.name === 'Pidgey');
  t('Players tab shows the backdrop', d.getElementById('bgtext_p2').textContent.startsWith('Sprite') && d.getElementById('bgrm_p2').style.display === '');
  w.setSeg('bg_side', 'p1'); w.setSeg('bg_type', 'card');
  await w.setBackdrop(); await wait(30);
  t('card-art backdrop saved for P1 (high-res)', store.p1_bg && store.p1_bg.type === 'card' && store.p1_bg.url === 'https://i/a-2/high.jpg');
  await w.swapSides(); await wait(30);
  t('swap moves backdrops with the players', store.p2_bg.type === 'card' && store.p1_bg.type === 'sprite');
  w.eval("currentCard = { name: 'Switch', image: 'https://i/z' }");
  w.setSeg('bg_type', 'sprite'); w.setSeg('bg_side', 'p1');
  const nb = posts.length; await w.setBackdrop(); await wait(20);
  t('sprite refused for a card without a Pokemon', posts.length === nb);
  await w.clearBackdrop('p1'); await wait(30);
  t('remove clears one backdrop only', !('p1_bg' in store) && 'p2_bg' in store);
  await w.setStrength('bold'); await wait(30);
  t('strength saved and shown', store.bg_strength === 'bold' && d.querySelector('.seg[data-for=bg_strength] button[data-v=bold]').classList.contains('on'));

  // Steppers, dirty marker, segmented controls, cancelable dialog
  d.getElementById('p1_prizes').value = '6';
  w.step('p1_prizes', 1);
  t('stepper respects max (prizes <= 6)', d.getElementById('p1_prizes').value === '6');
  w.step('p1_prizes', -1);
  t('stepper decrements', d.getElementById('p1_prizes').value === '5');
  t('update button flagged as unsaved', d.getElementById('btnUpdate').classList.contains('dirty'));
  await w.broadcast(); await wait(30);
  t('dirty flag clears after update', !d.getElementById('btnUpdate').classList.contains('dirty'));
  w.setSeg('slot', 'p2');
  t('segmented slot sets hidden value', d.getElementById('slot').value === 'p2' && d.querySelector('.seg[data-for=slot] button[data-v=p2]').classList.contains('on'));
  w.setSeg('slot', 'p1');
  const nPosts = posts.length;
  const rg = w.resetGame(); await wait(20);
  d.getElementById('dlgCancel').click(); await rg; await wait(20);
  t('cancelling the dialog does not save', posts.length === nPosts);
  d.querySelector('#results .card-item').querySelector('img').click();
  t('previewed card is highlighted', d.querySelector('#results .card-item').classList.contains('sel'));

  // New event
  const ne = w.newEvent(); await wait(20);
  t('confirm dialog is shown', d.getElementById('scrim').classList.contains('show'));
  d.getElementById('dlgOk').click(); await ne; await wait(30);
  t('dialog closes after confirm', !d.getElementById('scrim').classList.contains('show'));
  t('new event clears data, keeps colors/rarities/strength', store.standings.length===0 && !('p2_bg' in store) && store.bg_strength==='bold' && store.p1.name==='Player 1' && store.p1_color==='#0072ff' && store.rarity_enabled.length>0);

  // Tabs
  w.showTab('standings');
  t('tab switching', d.getElementById('tab-standings').classList.contains('active') && !d.getElementById('tab-match').classList.contains('active'));
  console.log(errs.length ? 'script errors: ' + errs.join('; ') : 'no script errors');
  process.exit(0);
})();
