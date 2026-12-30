call('stop');m.fixture('reset');var creation=m.fixture('board_create');test('board fixture created '+JSON.stringify(creation),creation.ok);
var data={expires:Date.now()+60000,rows:[{key:'home',label:'家园',status:'running',message:'正在浇水',tick:Date.now()},{key:'rank',label:'排位',status:'completed',message:'完成'}]};
m.__flashliteTaskBoardV1(data);var r=m.fixture('board_stats');test('auto complete is first item',r.text.indexOf('自动完成')===0);test('rows and original tasks retained',r.text.indexOf('正在浇水')>=0&&r.text.indexOf('原有通缉任务')>=0);
test('potion stamina formula 50 and 10',r.text.indexOf('储备体力：190')>=0);
var old=r.refreshes;m.__flashliteTaskBoardV1(data);r=m.fixture('board_stats');test('unchanged data does not reset scroll or redraw',r.refreshes===old);test('no duplicate prefix',r.text.split('自动完成').length===2);
data.rows[0].status='completed';data.rows[0].message='已完成家园';m.__flashliteTaskBoardV1(data);test('live completion update',m.fixture('board_stats').text.indexOf('已完成家园')>=0);
m.fixture('board_native_refresh');m.__flashliteTaskBoardV1(data);test('native quest refresh reapplies prefix exactly once',m.fixture('board_stats').text.split('自动完成').length===2);
data.rows[0].status='running';data.rows[0].tick=Date.now()-120000;m.__flashliteTaskBoardV1(data);test('stale running status is not shown as live',m.fixture('board_stats').text.indexOf('运行状态已过期')>=0);
var originalLog=console.log,received=[];console.log=function(s){received.push(s)};m.fixture('board_link','flashlite_daily_start');console.log=originalLog;test('explicit click routes daily action',received.indexOf('FLASHLITE_DAILY_START')>=0);test('custom link not forwarded to game quest handler',m.fixture('board_stats').originalClicks===0);
m.fixture('board_link','original');test('original quest links preserved',m.fixture('board_stats').originalClicks===1);
m.__flashliteTaskBoardV1({expires:Date.now()-1,rows:data.rows});r=m.fixture('board_stats');test('yesterday entries removed',r.text.indexOf('打开助手载入今日日常')>=0&&r.text.indexOf('正在浇水')<0);
m.__flashliteTaskBoardV1({expires:Date.now()+60000,rows:[]});test('empty plan handled',m.fixture('board_stats').text.indexOf('今日未勾选任务')>=0);

m.fixture('board_counts','2,6');m.__flashliteTaskBoardV1(data);test('inventory changes update stamina',m.fixture('board_stats').text.indexOf('储备体力：160')>=0);
await sleep(1300);m.fixture('board_link','flashlite_daily_bag');test('stamina click opens original bag once',m.fixture('board_stats').bagOpens===1);test('bag link never sent to quest handler',m.fixture('board_stats').originalClicks===1);
m.fixture('board_counts','0,0');m.__flashliteTaskBoardV1(data);test('zero stock shows zero stamina',m.fixture('board_stats').text.indexOf('储备体力：0')>=0);
