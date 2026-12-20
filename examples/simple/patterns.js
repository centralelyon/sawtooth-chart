// Each example contains one monotone series, ending at 1234.
export const patterns = [
  {id:'steady', title:'Steady growth', description:'Constant growth produces evenly spaced teeth.', values:Array.from({length:9}, (_,i)=>1234*i/8)},
  {id:'acceleration', title:'Accelerating growth', description:'Growth speeds up: slopes steepen and teeth become narrower.', values:[0,20,60,130,240,400,620,900,1234]},
  {id:'plateau', title:'Growth with a plateau', description:'The cumulative value stays at 450 from time 3 to 5, then growth resumes.', values:[0,150,300,450,450,450,700,950,1234]},
  {id:'anomaly', title:'A sudden growth anomaly', description:'A jump from 300 to 934 in one interval creates several narrow teeth before the earlier pace resumes.', values:[0,100,200,300,934,1034,1134,1184,1234]}
];
