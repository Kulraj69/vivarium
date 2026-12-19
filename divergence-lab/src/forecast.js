// A synthetic-only city classifier. No scenario labels or future inputs.
const Forecast=(()=>{
  const fields=['shortShare','weekChange','reducedPayShare','salesLoss','unpaidShare'];
  function features(history){
    if(history.length!==21 || history.some((x,i)=>x.day!==i+1)) throw Error('Provide days 1–21 only');
    const a=history[13],b=history[20];
    return [b.short/2400,(b.short-history[16].short)/2400,b.shifted/2400,1-b.volume/a.volume,b.gap/(b.paid+b.gap)];
  }
  const sigmoid=x=>1/(1+Math.exp(-x));
  function predict(weights,history){
    const x=features(history);
    return sigmoid(x.reduce((z,value,j)=>z+weights.coef[j]*(value-weights.mu[j])/weights.sd[j],weights.intercept));
  }
  return {fields,features,predict,sigmoid};
})();
if(typeof module!=='undefined') module.exports=Forecast;
