package fixture {import base.ApplicationData;public class GuildEventsFixture {
 public static var stats:Object,cross:Object,mix:Object,local:Object,completed:Boolean=false;
 public static function reset():void {
  stats={entries:0,bookings:0,queries:0,leaves:0};completed=false;cross={canEnter:1,gvgBattleStatus:2,round:1,battleFiledData:{status:2}};mix={battleFieldData:{status:1}};local=null;
  if(State.mode.indexOf('ge_')!=0)return;
  ApplicationData.singleton.selfInfo={guild:{guildId:State.mode=='ge_none'?'0':'42'}};
  ApplicationData.singleton.globelInfo={sceneId:1,sceneToId:1};
  if(State.mode=='ge_fight')SealedFixture.model.npcs=[new GuildBeastNpc()];
 }
 public static function warInfo():Object{if(State.mode=='ge_final')return {status:4,round:3,canEnter:false,signedUpCrossGvg:0,canEnterMixGvg:false};return {status:State.mode=='ge_closed'?1:2,round:1,canEnter:State.mode!='ge_denied',can_enter_status:2,signedUpCrossGvg:State.mode.indexOf('ge_cross')==0?1:0,canEnterMixGvg:State.mode.indexOf('ge_mix')==0};}
 public static function reply(id:int,req:Object):Object {
  var data:Object;
  if(id==91){if(req.type!=1)throw new Error('booking mutation forbidden');stats.bookings++;data={hasCaptureEndSec:true,hasCaptureBookingTimes:true,hasServerTime:State.mode!='ge_bad_booking',captureBookingTimes:State.mode=='ge_no_booking'?0:100,serverTime:State.mode=='ge_future'?90:101,captureEndSec:State.mode=='ge_expired'?0:1000,difficulty:2,useMmDungeon:State.mode.indexOf('ge_mm')==0};}
   else {stats.queries++;data={hasRemainderSecond:true,hasGuildBeastCurrentHp:true,hasGuildBeastMaxHp:true,remainderSecond:State.mode=="ge_dead"?0:100,guildBeastCurrentHp:State.mode=='ge_dead'?0:10,guildBeastMaxHp:100,hasRemainderPrizeTimes:true,remainderPrizeTimes:State.mode=='ge_mm_empty'||State.mode=='ge_mm_exit_fail'?0:1};if(id==261122)data={beastDungeon:data};}
  if(id!=91&&completed)data.remainderSecond=0;
  return {error:0,serverMessage:data};
 }
 public static function finishWar():void{cross.battleFiledData.status=5;mix.battleFieldData.status=3;if(local)local.battleStatus=5;}
}}
package fixture {public class GuildBeastNpc {public var isDestroyed:Boolean=false;public function getCfg():Object{return {id:991,battleNpcType:6};}}}
package com.tencent.morefun.naruto.plugin.gvg {public class GvgPlugin {}}
package gvg.command {import flash.events.*;import fixture.*;public class RequestGvgInfoCommand extends EventDispatcher {public var gvgInfo:Object;public function call():void{gvgInfo=GuildEventsFixture.warInfo();GroupFixture.finish(this);}}}
package gvg.command {import fixture.*;import com.tencent.morefun.naruto.plugin.gvg.view.GVGMainView;public class OpenGvgPanelCommand {public function call():void{GuildEventsFixture.stats.entries++;new GVGMainView();}}}
package com.tencent.morefun.naruto.plugin.gvg.view {import fixture.*;public class GVGMainView extends Box {private var gvgData:Object={battleStatus:2};public function GVGMainView(){GuildEventsFixture.local=gvgData;}}}
package crossgvg.command {import fixture.*;import flash.events.*;public class QueryCrossGvgInfoCommand extends EventDispatcher {public function QueryCrossGvgInfoCommand(k:int){}public function call():void{if(State.mode=='ge_cross_denied')GuildEventsFixture.cross.canEnter=2;GroupFixture.finish(this);}}}
package crossgvg.command {import fixture.*;import com.tencent.morefun.naruto.plugin.crossgvg.view.CrossgvgQualifiersView;public class OpenCrossgvgBattleFieldCommand {public function OpenCrossgvgBattleFieldCommand(k:int){if(k!=0)throw new Error('participant only');}public function call():void{GuildEventsFixture.stats.entries++;new CrossgvgQualifiersView();}}}
package com.tencent.morefun.naruto.plugin.crossgvg.view {public class CrossgvgQualifiersView extends fixture.Box {}}
package com.tencent.morefun.naruto.plugin.gvg.view {import fixture.*;public class MixGvgEnterView extends Box {public function show():void{GuildEventsFixture.stats.entries++;if(State.mode=='ge_mix_queue')return;close();new MixGvgMainView();}}}
package com.tencent.morefun.naruto.plugin.gvg.view {public class MixGvgMainView extends fixture.Box {}}
package guildBeast.command {import fixture.*;import flash.events.*;import base.ApplicationData;public class RequestEnterGuildBeastDungeonCommand extends EventDispatcher {public function call():void{GuildEventsFixture.stats.entries++;ApplicationData.singleton.globelInfo={sceneId:State.mode.indexOf("ge_mm")==0?903:900,sceneToId:State.mode.indexOf("ge_mm")==0?903:900};GroupFixture.finish(this);}}}
package guildBeast.command {
 import fixture.*;import flash.events.*;import base.ApplicationData;
 public class RequestLeaveGuildBeastDungeonCommand extends EventDispatcher {
  public function call():void {
   GuildEventsFixture.stats.leaves++;
   if(State.mode=='ge_mm_exit_fail'){var cmd:Object=this;State.later(function():void{cmd.dispatchEvent(new Event('faild'));});return;}
   ApplicationData.singleton.globelInfo.sceneToId=1;
   if(State.mode.indexOf('ge_mm')==0)GroupFixture.finish(this);
  }
 }
}
package serverProto.guild {public dynamic class ProtoGuildBeastCaptureBookingRequest {}}
package serverProto.guild {public dynamic class ProtoGuildBeastCaptureBookingResponse {}}
package serverProto.guild {public dynamic class ProtoGetGuildBeastDungeonShowInfoRequest {}}
package serverProto.guild {public dynamic class ProtoGetGuildBeastDungeonShowInfoResponse {}}
package serverProto.mmDungeon {public dynamic class ProtoGetMMDungeonShowInfoRequest {}}
package serverProto.mmDungeon {public dynamic class ProtoGetMMDungeonShowInfoResponse {}}
