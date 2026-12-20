import {sawtoothSvg} from '../../packages/javascript/sawtooth-chart.js';
export function renderPattern(pattern) {
  const data = pattern.values.map((value,time)=>({time,value}));
  const points = data.map(d=>`${92+d.time/(data.length-1)*688},${214-d.value/1234*180}`).join(' ');
  const original = `<g font-family="sans-serif" font-size="13" fill="#1f2937"><text x="92" y="24">Original cumulative line</text><text x="40" y="218">0</text><text x="40" y="40">1234</text><text x="92" y="238">0</text><text x="770" y="238">8</text><text x="400" y="245">Time</text></g><path d="M92 34V214H780" fill="none" stroke="#aaa"/><polyline points="${points}" fill="none" stroke="#2166ac" stroke-width="3"/>`;
  let saw = sawtoothSvg(data,{time:'time',cumulative:'value',binSize:200},{bandHeight:180,title:'Sawtooth: cumulative value wrapped every 200'});
  // Zero-growth observations do not produce cumbin rows. Draw their flat spans.
  const flats = data.slice(1).flatMap((d,i) => {
    if (d.value !== data[i].value) return [];
    const y = 214 - (d.value % 200) / 200 * 180;
    return [`<line x1="${92+i/8*688}" x2="${92+d.time/8*688}" y1="${y}" y2="${y}" stroke="#2166ac" stroke-width="2.4"/>`];
  }).join('');
  saw = saw.replace('</svg>', flats + '</svg>');
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 520" role="img" aria-label="${pattern.title}: original line and sawtooth"><rect width="800" height="520" fill="white"/>${original}${saw.replace('<svg ', '<svg y="260" width="800" height="252" ')}</svg>`;
}
