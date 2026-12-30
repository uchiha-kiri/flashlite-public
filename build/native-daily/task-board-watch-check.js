call('stop');
m.fixture('reset');
test('board fixture created', m.fixture('board_create').ok);
var taskRows = [
 {key:'home',label:'家园',status:'running',message:'正在浇水',tick:Date.now()},
 {key:'rank',label:'排位',status:'completed',message:'完成'}];
var data = {expires:Date.now()+60000, rows:taskRows, merchant:['昨日已购买']};
var watches = [{time:'18:00',label:'监视条目',state:'已暂停'}];
function draw() { m.__flashliteTaskBoardV1(data,2,watches); return m.fixture('board_stats'); }
var r = draw();
test('auto action retained', r.text.indexOf('自动完成')===0);
test('compact pending row only', r.text.includes('家园') && !r.text.includes('排位') && !r.text.includes('正在浇水'));
test('live watch below stamina, no duplicated summaries',r.text.indexOf('黑市监视中')>r.text.indexOf('储备体力') && !r.text.includes('监视条目') && !r.text.includes('昨日已购买') && !r.text.includes('原有通缉任务'));
for(var state of [0,1,3,4]){
 m.__flashliteTaskBoardV1(data,state,[]);test('inactive state '+state+' clears watch',!m.fixture('board_stats').text.includes('黑市监视中'));
}
r=draw();
test('potion formula', r.text.includes('储备体力：190'));
test('stable render', draw().refreshes===r.refreshes);
taskRows[0].status='completed';
test('completed row disappears immediately', !draw().text.includes('家园'));
m.fixture('board_native_refresh');
test('no duplicate action after native refresh', draw().text.split('自动完成').length===2);
taskRows[0].status='stopped';
test('unfinished row returns', draw().text.includes('家园'));
m.fixture('board_counts','2,6');
test('inventory update', draw().text.includes('储备体力：160'));
await sleep(1300);m.fixture('board_link','flashlite_daily_bag');
test('green stamina opens inventory once', m.fixture('board_stats').bagOpens===1);
m.fixture('board_narrow');r=draw();
test('narrow view wraps inside scrollbar', r.layout.wordWrap && r.layout.multiline && r.layout.width<=184);
data.expires=Date.now()-10;
test('stale assistant tasks cleared', !draw().text.includes('家园'));
