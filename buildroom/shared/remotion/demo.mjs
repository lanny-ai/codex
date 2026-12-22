#!/usr/bin/env node
/*
 * Overlay demo: proves the Remotion layers fit the existing ffmpeg pipeline.
 *   1. makes a stand-in clip with ffmpeg (a color test pattern with a quiet tone, never a person),
 *   2. renders the 9:16 end card, lower third and captions from the props (render.mjs),
 *   3. lays the lower third (from 0.5 s) and the captions over the clip with ffmpeg's overlay filter,
 *   4. appends the end card (with silence under it) and writes one 9:16 MP4,
 *   5. pulls three frames out of the result for a quick look.
 *
 * Usage: node demo.mjs [props.json] [--out demo/] [--skip-render]
 * Output: demo/demo_9x16.mp4, demo/frame_*.png, demo/demo.json (commands and timings)
 */
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const opt = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const specPath = argv.find((a, i) => !a.startsWith('--') && argv[i - 1] !== '--out') || path.join(HERE, 'sample', 'props.json');
const out = path.resolve(opt('--out', path.join(HERE, 'demo')));
const FF = process.env.FFMPEG || 'ffmpeg';
const log = { spec: specPath, steps: [] };

function run(label, cmd, args) {
  const t0 = performance.now();
  const r = spawnSync(cmd, args, { stdio: ['ignore', 'inherit', 'pipe'], encoding: 'utf8' });
  const secs = +((performance.now() - t0) / 1000).toFixed(2);
  log.steps.push({ step: label, secs, cmd: [cmd, ...args].join(' ') });
  if (r.status !== 0) { console.error(r.stderr?.slice(-2000)); throw new Error(`${label} failed (exit ${r.status})`); }
  console.log(`${label}: ${secs}s`);
  return secs;
}

fs.mkdirSync(out, { recursive: true });
const spec = JSON.parse(fs.readFileSync(specPath, 'utf8'));
const id = spec.id || path.basename(specPath, '.json');
const fps = spec.fps || 30;
const leadIn = 0.5; // the lower third comes in half a second after the first word frame

// 1. render the 9:16 layers
if (!argv.includes('--skip-render')) {
  run('remotion render (9x16: end card, lower third, captions)', process.execPath, [path.join(HERE, 'render.mjs'), specPath, '--ratios', '9x16', '--out', out, '--stills']);
}
const report = JSON.parse(fs.readFileSync(path.join(out, `${id}.remotion.json`), 'utf8'));
const piece = c => report.renders.find(r => r.composition === c && r.ratio === '9x16');
const [end, lt, cap] = ['EndCard', 'LowerThird', 'Captions'].map(piece);
if (!end || !cap || end.error || cap.error) throw new Error('the 9x16 end card and captions must render first');

// 2. the stand-in footage: as long as the captions, 1080x1920, 30 fps, a quiet 220 Hz tone
const clip = path.join(out, 'testclip_9x16.mp4');
const clipDur = Math.ceil(cap.seconds * 10) / 10;
run('ffmpeg test clip', FF, ['-y', '-v', 'error',
  '-f', 'lavfi', '-i', `testsrc2=size=1080x1920:rate=${fps}:duration=${clipDur}`,
  '-f', 'lavfi', '-i', `sine=frequency=220:sample_rate=48000:duration=${clipDur}`,
  '-filter_complex', '[1:a]volume=-18dB,aformat=channel_layouts=stereo[a]', '-map', '0:v', '-map', '[a]',
  '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', clip]);

// 3 + 4. overlay the alpha layers, then append the end card with silence under it
const final = path.join(out, `demo_9x16.mp4`);
const inputs = ['-i', clip, '-i', cap.out, '-i', end.out, '-f', 'lavfi', '-t', String(end.seconds), '-i', 'anullsrc=r=48000:cl=stereo'];
let fc = `[0:v][1:v]overlay=0:0:eof_action=pass[c]`;
let last = 'c';
if (lt && !lt.error) {
  inputs.push('-i', lt.out);
  fc += `;[4:v]setpts=PTS+${leadIn}/TB[lt];[c][lt]overlay=0:0:eof_action=pass[l]`;
  last = 'l';
}
fc += `;[${last}]format=yuv420p,setsar=1[body];[2:v]fps=${fps},format=yuv420p,setsar=1[endv]` +
      `;[body][0:a][endv][3:a]concat=n=2:v=1:a=1[v][a]`;
run('ffmpeg overlay + append end card', FF, ['-y', '-v', 'error', ...inputs, '-filter_complex', fc, '-map', '[v]', '-map', '[a]',
  '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-r', String(fps),
  '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', final]);

// 5. frames to look at: lower third and captions together, captions alone, the end card holding
const shots = { lowerthird_and_captions: leadIn + 1.6, captions: clipDur - 2.0, endcard: clipDur + end.seconds - 0.5 };
for (const [name, t] of Object.entries(shots)) {
  run(`frame ${name}`, FF, ['-y', '-v', 'error', '-ss', t.toFixed(2), '-i', final, '-frames:v', '1', path.join(out, `frame_${name}.png`)]);
}
log.output = final;
log.duration = +(clipDur + end.seconds).toFixed(2);
log.renders = report.renders.map(r => ({ composition: r.composition, ratio: r.ratio, video_secs: r.seconds, render_secs: r.render_secs }));
fs.writeFileSync(path.join(out, 'demo.json'), JSON.stringify(log, null, 1));
console.log(`wrote ${final} (${log.duration}s)`);
