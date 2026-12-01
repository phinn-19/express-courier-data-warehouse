/* Apache ECharts, kept local. No business aggregation takes place in this module. */
'use strict';
window.BICharts = (() => {
  const colors=['#00aaa2','#2774ee','#8acfd3','#7898b9','#b0c7e8'];
  const instances=new Map();
  const fmt=x=>x==null?'Chưa xác định':Number(x).toLocaleString('vi-VN',{maximumFractionDigits:2});
  function clear(){for(const c of instances.values())c.dispose();instances.clear();}
  function base(){return {color:colors,animation:false,textStyle:{fontFamily:'Be Vietnam Pro, Segoe UI, sans-serif',fontSize:11,color:'#60738b'},aria:{enabled:true},tooltip:{trigger:'axis',confine:true,renderMode:'richText',backgroundColor:'#fff',borderColor:'#dce5ef',textStyle:{fontSize:11,color:'#263f5c'},valueFormatter:fmt},legend:{top:0,right:0,itemWidth:10,itemHeight:10,textStyle:{fontSize:10,color:'#62758d'},type:'scroll'},grid:{left:12,right:16,top:44,bottom:20,containLabel:true}}}
  function draw(el,data,type='line',onClick){
    const old=instances.get(el.id);if(old){old.dispose();instances.delete(el.id)}
    if(!window.echarts){el.textContent='Không tải được thư viện biểu đồ. Xem bảng chi tiết.';return}
    const chart=echarts.init(el,null,{renderer:'canvas'});instances.set(el.id,chart);
    let option=base();let labels=[...new Set(data.flatMap(d=>d.series.map(r=>r.key)))];
    if(type==='donut'){
      option={...option,tooltip:{...option.tooltip,trigger:'item'},legend:{orient:'vertical',left:'57%',top:'middle',textStyle:{fontSize:11},formatter:name=>name+'  '+fmt(data[0].series.find(r=>r.label===name)?.value)},graphic:[{type:'text',left:'20%',top:'44%',style:{text:fmt(data[0].total?.value),fill:'#14223c',fontSize:18,fontWeight:600}},{type:'text',left:'24%',top:'54%',style:{text:data[0].unit||'',fill:'#718198',fontSize:11}}],series:[{type:'pie',radius:['56%','77%'],center:['29%','50%'],label:{show:false},emphasis:{label:{show:true,fontSize:13,fontWeight:600}},itemStyle:{borderColor:'#fff',borderWidth:3},data:data[0].series.filter(r=>r.value!=null&&r.value>=0).map(r=>({name:r.label,value:r.value,key:r.key}))}]};
    }else if(type==='bars'){
      const rs=data[0].series.filter(r=>r.value!=null).sort((a,b)=>b.value-a.value).slice(0,12).reverse();
      option={...option,grid:{...option.grid,left:8,right:40,top:16},legend:{show:false},xAxis:{type:'value',splitLine:{lineStyle:{color:'#edf1f7'}},axisLabel:{fontSize:10}},yAxis:{type:'category',data:rs.map(r=>r.label),axisLine:{show:false},axisTick:{show:false},axisLabel:{width:120,overflow:'truncate',fontSize:10}},series:[{type:'bar',name:data[0].metric.label,barMaxWidth:16,data:rs.map(r=>({value:r.value,key:r.key,label:r.label})),itemStyle:{borderRadius:[0,3,3,0]}}]};
    }else{
      option.xAxis={type:'category',data:labels.map(k=>data.flatMap(d=>d.series).find(r=>r.key===k)?.label??k),axisTick:{show:false},axisLine:{lineStyle:{color:'#dce4ef'}},axisLabel:{fontSize:10,hideOverlap:true}};
      option.yAxis={type:'value',splitLine:{lineStyle:{color:'#edf1f7'}},axisLabel:{fontSize:10}};
      const units=[...new Set(data.map(d=>d.unit))];
      if(units.length===2){option.yAxis=units.map((unit,i)=>({type:'value',name:unit,position:i?'right':'left',splitLine:{show:!i,lineStyle:{color:'#edf1f7'}},axisLabel:{fontSize:10}}));}
      option.series=data.map((d,i)=>({name:d.metric.label,type:type==='bar'||type==='stacked'||(type==='combo'&&i===0)?'bar':'line',
        stack:type==='stacked'?'total':undefined,yAxisIndex:units.length===2?units.indexOf(d.unit):0,barMaxWidth:24,
        data:labels.map(k=>{const row=d.series.find(r=>r.key===k);return {value:row?.value??null,key:k,date_from:row?.date_from,date_to_exclusive:row?.date_to_exclusive}}),
        smooth:.2,symbol:'circle',symbolSize:5,showSymbol:labels.length<35,connectNulls:false,
        itemStyle:{borderRadius:[3,3,0,0]},lineStyle:{width:2.5},areaStyle:type==='area'?{opacity:.12}:undefined}));
      if(labels.length>45)option.dataZoom=[{type:'inside'},{type:'slider',height:12,bottom:0}];
    }
    chart.setOption(option);if(onClick)chart.on('click',p=>onClick(p.data,p));return chart;
  }
  function cube(el,x,type){
    const old=instances.get(el.id);if(old)old.dispose();
    const chart=echarts.init(el);instances.set(el.id,chart);let o=base();const metric=Object.keys(x.metrics)[0];
    if(type==='heatmap'){
      const xs=[...new Set(x.cells.map(c=>c.labels[0]))],ys=[...new Set(x.cells.map(c=>c.labels[1]))];
      const values=x.cells.filter(c=>c.values[metric].value!=null).map(c=>[xs.indexOf(c.labels[0]),ys.indexOf(c.labels[1]),c.values[metric].value]);
      o={...o,tooltip:{...o.tooltip,trigger:'item',formatter:p=>`${xs[p.value[0]]}\n${ys[p.value[1]]}\n${fmt(p.value[2])} ${x.metrics[metric].unit}`},grid:{left:12,right:16,top:12,bottom:60,containLabel:true},xAxis:{type:'category',data:xs,splitArea:{show:true},axisLabel:{fontSize:10}},yAxis:{type:'category',data:ys,axisLabel:{width:120,overflow:'truncate',fontSize:10}},visualMap:{min:0,max:Math.max(1,...values.map(v=>v[2])),calculable:true,orient:'horizontal',left:'center',bottom:0,inRange:{color:['#edf8f7','#87d8d1','#008d8a']}},series:[{name:x.metrics[metric].label,type:'heatmap',data:values,itemStyle:{borderColor:'#fff',borderWidth:2}}]};
    }else{
      const nodes=new Map();const links=x.cells.filter(c=>c.values[metric].value>0).map(c=>{const a='from:'+c.keys[0],b='to:'+c.keys[1];nodes.set(a,c.labels[0]);nodes.set(b,c.labels[1]);return {source:a,target:b,value:c.values[metric].value}});
      o={...o,tooltip:{...o.tooltip,trigger:'item',formatter:p=>p.dataType==='edge'?`${nodes.get(p.data.source)} → ${nodes.get(p.data.target)}\n${fmt(p.data.value)} kiện`:nodes.get(p.name)},series:[{type:'sankey',nodeWidth:14,nodeGap:20,left:'5%',right:'25%',top:24,bottom:24,data:[...nodes].map(([name,label])=>({name,label:{formatter:()=>label,color:'#405a75',fontSize:10}})),links,lineStyle:{color:'source',opacity:.2,curveness:.5},emphasis:{focus:'adjacency'}}]};
    }
    chart.setOption(o);
  }
  const observer=new ResizeObserver(()=>{for(const c of instances.values())c.resize()});
  observer.observe(document.documentElement);
  return {draw,cube,clear,resize:()=>{for(const c of instances.values())c.resize()}};
})();
