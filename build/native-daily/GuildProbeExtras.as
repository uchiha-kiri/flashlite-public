package fixture {
 import base.ApplicationData;
 public class GuildFixture {
  public static var donated:int,limit:int,remaining:int,total:int,contribution:int,free:int,stats:Object;
  public static function reset():void {
   donated=State.mode=='guild_partial'?200:State.mode=='guild_done'||State.mode=='guild_poor_contribution'?900:0;limit=State.mode=='guild_high_cap'?1200:900;
   remaining=State.mode=='guild_done'?0:State.mode=='guild_normal'||State.mode=='guild_partial'||State.mode=='guild_after_free'?2:1;total=2;free=State.mode=='guild_poor_contribution'?0:1;contribution=500;
   if(State.mode=='guild_poor_contribution'||State.mode=='guild_after_free')contribution=5;
   stats={donations:0,money:0,gold:0,starts:0,claims:0,queries:0,donationQueries:0,order:[]};
   ApplicationData.singleton.selfInfo.money=State.mode=='guild_poor_money'?1000:10000000;
   ApplicationData.singleton.selfInfo.guild=State.mode=='guild_none'?null:{guildName:'fixture'};
  }
 }
}
package guild {import base.ApplicationData;public class GuildUtils {
 public static function hasGuild():Boolean{return Boolean(ApplicationData.singleton.selfInfo.guild&&ApplicationData.singleton.selfInfo.guild.guildName);}
}}
package com.tencent.morefun.naruto.plugin.guild.command {import flash.events.*;import fixture.*;public class RequestGuildDonationInfoCommand extends EventDispatcher {
 public var moneyContributed:int,maxMoneyContribute:int;
 public function call():void {GuildFixture.stats.donationQueries++;State.later(function():void{moneyContributed=GuildFixture.donated;maxMoneyContribute=GuildFixture.limit;dispatchEvent(new Event('finish'));});}
}}
package com.tencent.morefun.naruto.plugin.guild.command {import flash.events.*;import fixture.*;import base.ApplicationData;public class RequestDonateGuildCommand extends EventDispatcher {
 public var moneyNum:int,yuanBaoNum:int;
 public function call():void {
  if(moneyNum<=0||moneyNum%3000||moneyNum>(GuildFixture.limit-GuildFixture.donated)*3000||moneyNum>ApplicationData.singleton.selfInfo.money||yuanBaoNum!=0)throw new Error('invalid donation');
  GuildFixture.stats.donations++;GuildFixture.stats.money+=moneyNum;GuildFixture.stats.gold+=yuanBaoNum;GuildFixture.stats.order.push('donate');
  State.later(function():void{
   if(State.mode=='guild_donation_error'){dispatchEvent(new Event('faild'));return;}
   if(State.mode!='guild_stale_donation'){GuildFixture.donated+=moneyNum/3000;ApplicationData.singleton.selfInfo.money-=moneyNum;GuildFixture.contribution+=moneyNum/3000;}
   dispatchEvent(new Event('finish'));
  });
 }
}}
package com.tencent.morefun.naruto.plugin.guild.command {import flash.events.*;import fixture.*;public class GetLuckyWheelProtoCommand extends EventDispatcher {
 public var result:Object;
 public function call():void {GuildFixture.stats.queries++;State.later(function():void{result={remainRollCount:GuildFixture.remaining,totalRollCount:GuildFixture.total,rollCost:100,currentContri:GuildFixture.contribution,freeFlag:GuildFixture.free,awardList:[{id:99,num:1}]};dispatchEvent(new Event('finish'));});}
}}
package com.tencent.morefun.naruto.plugin.guild.command {import flash.events.*;import fixture.*;public class LuckyWheelLotteryProtoCommand extends EventDispatcher {
 public var type:int=0,result:Object;
 public function call():void {
  if(type==0){
   if(GuildFixture.remaining<=0||GuildFixture.stats.starts!=GuildFixture.stats.claims)throw new Error('invalid/repeated spin');
   if(!GuildFixture.free&&GuildFixture.contribution<100)throw new Error('insufficient contribution');
   GuildFixture.stats.starts++;GuildFixture.stats.order.push('spin');
  }else if(type==1){if(GuildFixture.stats.starts!=GuildFixture.stats.claims+1)throw new Error('duplicate claim');GuildFixture.stats.claims++;GuildFixture.stats.order.push('claim');}
  else throw new Error('wrong operation');
  State.later(function():void{
   if(State.mode=='guild_spin_error'&&type==0){result=null;dispatchEvent(new Event('finish'));return;}
   if(type==1){if(State.mode!='guild_stale_spin')GuildFixture.remaining--;if(!GuildFixture.free)GuildFixture.contribution-=100;GuildFixture.free=0;}
   result={type:type,awardIdx:0};dispatchEvent(new Event('finish'));
  });
 }
}}
