// where a running node program is: node work/where.mjs PID      (opens its inspector, pauses it three times, prints the stacks, lets it go on)
const pid = +process.argv[2]; process._debugProcess(pid); await new Promise(r => setTimeout(r, 1500));
const [t] = await (await fetch('http://127.0.0.1:9229/json')).json(), ws = new WebSocket(t.webSocketDebuggerUrl); let id = 0; const send = (method, params = {}) => ws.send(JSON.stringify({ id: ++id, method, params })); let n = 0;
ws.onopen = () => { send('Debugger.enable'); send('Debugger.pause'); };
ws.onmessage = async e => { const m = JSON.parse(e.data); if (m.method !== 'Debugger.paused') return; console.log('--', ++n); for (const f of m.params.callFrames.slice(0, 9)) console.log('  ', f.functionName || '(anonymous)', f.url.split('/').slice(-2).join('/') + ':' + (f.location.lineNumber + 1) + ':' + f.location.columnNumber); send('Debugger.resume'); if (n > 2) { setTimeout(() => process.exit(), 200); return; } setTimeout(() => send('Debugger.pause'), 1500); };
setTimeout(() => { console.log('no answer'); process.exit(1); }, 20000);
