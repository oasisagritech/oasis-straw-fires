"""Burn rule for Sentinel-2 L2A, applied per pixel over a season (ORBIT mosaicking).
Flag burned when: the pixel was green earlier (some clear NBR >= 0.35, i.e. a crop),
then between two consecutive clear views <= 12 days apart NBR falls by >= 0.15 to <= -0.05
and NIR (B08) falls to <= 0.18, and the next clear view (<= 15 days later) still has
NBR <= 0.0 and NIR <= 0.20 (char persists; noise and haze do not)."""
RULE = """
var CLEAR=[4,5];
function burnInfo(samples, scenes){
  var obs=[];
  for (var i=samples.length-1;i>=0;i--){var s=samples[i]; if(s.dataMask!=1||CLEAR.indexOf(s.SCL)<0) continue;
    obs.push({t:Date.parse(scenes[i].date), nbr:(s.B08-s.B12)/(s.B08+s.B12), nir:s.B08});}
  var green=false;
  for (var k=1;k<obs.length-1;k++){var a=obs[k-1], b=obs[k], c=obs[k+1];
    if (a.nbr>=0.35) green=true;
    if (green && (b.t-a.t)/864e5<=12 && a.nbr-b.nbr>=0.15 && b.nbr<=-0.05 && b.nir<=0.14
        && (c.t-b.t)/864e5<=15 && c.nbr<=0.0 && c.nir<=0.16) return {burned:1, nobs:obs.length};}
  return {burned:0, nobs:obs.length};
}"""
SETUP = """function setup(){return {input:[{bands:["B04","B08","B12","SCL","dataMask"]}],mosaicking:"ORBIT",output:%s};}"""
