/* Pure functions, shared by the standalone app and the Node regression checks. */
'use strict';
const Field = (() => {
  const decimal = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;
  function parse(csv) {
    const lines = csv.replace(/^\uFEFF/, '').replace(/(?:\r?\n)+$/, '').split(/\r?\n/);
    if (lines.length > 200) throw Error('Use at most 200 rows.');
    let width;
    return lines.map((line, i) => {
      const cells = line.split(',');
      if (cells.length > 200) throw Error('Use at most 200 columns.');
      if (width && cells.length !== width) throw Error('Row ' + (i + 1) + ' has a different number of cells.');
      width = cells.length;
      return cells.map((c, j) => {
        if (!decimal.test(c.trim()) || !Number.isFinite(+c) || +c < -60 || +c > 90)
          throw Error('Check row ' + (i+1) + ', column ' + (j+1) + '. Use numbers from −60 to 90 °C, without headings or empty cells.');
        return +c;
      });
    });
  }
  function analyze(grid, air, cell) {
    if (!Number.isFinite(air) || air < -60 || air > 60) throw Error('Enter air temperature from −60 to 60 °C.');
    if (!Number.isFinite(cell) || cell < 0.01 || cell > 1000) throw Error('Enter a cell width from 0.01 to 1,000 m.');
    const all = grid.flat().sort((a,b) => a-b);
    const quantile = p => {
      const x = (all.length-1)*p, i = Math.floor(x);
      return all[i]+(x-i)*(all[Math.ceil(x)]-all[i]);
    };
    const wet = quantile(.05), median = quantile(.50), dry = air+5;
    const valid = dry > wet;
    const hold = !valid ? 'The cool reference meets or exceeds the dry reference. Only temperatures are available. Check calibration and air temperature.'
      : median >= air+2 ? 'Widespread heat. Inspect the whole field, including zones below the local threshold. The coolest leaves may already be warm.' : '';
    const scores = grid.map(row => row.map(t => valid ? Math.max(0, Math.min(1, (t-wet)/(dry-wet))) : null));
    const rows=grid.length, cols=grid[0].length, zones=[];
    for(let y=0;y<rows;y+=10) for(let x=0;x<cols;x+=10){
      const w=Math.min(cols-x,10), h=Math.min(rows-y,10);
      let heat=0, temp=0;
      for(let r=y;r<y+h;r++) for(let c=x;c<x+w;c++){
        temp+=grid[r][c]; if(valid) heat+=scores[r][c];
      }
      const score=valid ? heat/(w*h) : null;
      const priority= !valid ? 'Unscored' : score>=.5-1e-12 ? 'Inspect first' : score>=.3-1e-12 ? 'Inspect' : 'Below flag';
      zones.push({id:String.fromCharCode(65+y/10)+(x/10+1),x,y,w,h,score,priority,
        area:w*h*cell*cell, mean:temp/(w*h),flag:valid && score>=.3-1e-12});
    }
    return {air,cell,grid,wet,dry,median,valid,hold,scores,rows,cols,zones};
  }
  function volume(hectares, mm, efficiency) {
    if (![hectares,mm,efficiency].every(Number.isFinite) || hectares<=0 || mm<0 || efficiency<=0 || efficiency>100) return null;
    const m3 = hectares * 10 * mm / (efficiency/100);
    return Number.isFinite(m3) ? m3 : null;
  }
  return {parse,analyze,volume};
})();
if(typeof module!=='undefined' && module.exports) module.exports=Field;
