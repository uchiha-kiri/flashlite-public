package fixture {
 public class SigninFixture {
  public static var stats:Object,today:int,boxes:Array,time:Number,late:Function;
  public static function reset():void {
   stats={queries:0,signs:0,claims:[],requests:[]};today=3;time=1793518200;late=null;
   boxes=[{boxId:7,awardStatus:1},{boxId:9,awardStatus:0},{boxId:11,awardStatus:2}];
   if(State.mode!='signin_normal')today=4;
   if(State.mode=='signin_signed'||State.mode=='signin_utc')boxes[1].awardStatus=1;
   if(State.mode=='signin_done'){boxes[0].awardStatus=2;boxes[1].awardStatus=2;}
   if(State.mode=='signin_sign_error'||State.mode=='signin_stale_sign'||State.mode=='signin_race'||State.mode=='signin_day_change'||State.mode=='signin_late'||State.mode=='signin_silent')today=3;
   if(State.mode=='signin_delay_only')today=1;
   if(State.mode=='signin_utc')time=1793549700; // 2026-11-02 00:15 Beijing, still Nov 1 UTC.
  }
  public static function data():Object {
   var d:Date=new Date((time+28800)*1000),statuses:Array=[],items:Array=[];
   for(var i:int=0;i<31;i++)statuses.push(5);
   statuses[d.dateUTC-1]=today;
   for each(var box:Object in boxes)items.push({boxId:box.boxId,awardStatus:box.awardStatus});
   if(State.mode=='signin_utc'){statuses[0]=1;statuses[1]=3;}
   if(State.mode=='signin_unknown')statuses[d.dateUTC-1]=99;
   if(State.mode=='signin_malformed')statuses=[];
   if(State.mode=='signin_duplicate')items.push({boxId:7,awardStatus:1});
   return {curTime:time,monthSignStatus:statuses,packageBoxes:items,totalMonthSignCount:6};
  }
  public static function request(id:int,req:Object,fn:Function):void {
   stats.requests.push(id);
   var code:int=0;
   if(id==12)stats.queries++;
   else if(id==13){
    stats.signs++;
    if(State.mode=='signin_sign_error')code=51;
    else if(State.mode!='signin_stale_sign')today=4;
    if(State.mode=='signin_race')code=51;
    if(State.mode=='signin_day_change')time+=86400;
    if(State.mode=='signin_normal')boxes[1].awardStatus=1;
    if(State.mode=='signin_utc')State.mode='signin_signed';
   }else if(id==14){
    stats.claims.push(req.boxId);
    if(State.mode=='signin_claim_error')code=51;
    else if(State.mode!='signin_stale_claim')for each(var b:Object in boxes)if(b.boxId==req.boxId)b.awardStatus=2;
   }else throw new Error('unexpected/paid signin protocol');
   if(State.mode=='signin_query_error')code=52;
   var reply:Object={clientMessage:req,error:code,errorStr:'fixture rejection',serverMessage:{ret:{code:code,msg:code?'fixture rejection':''},signInData:data()}};
   if(State.mode=='signin_bad_ret')reply.serverMessage.ret=null;
   if(State.mode=='signin_foreign')reply.clientMessage={};
   if(State.mode=='signin_silent'&&id==13)return;
   if(State.mode=='signin_late'&&id==13){late=function():void{fn(reply);};return;}
   State.later(function():void{fn(reply);});
  }
 }
}
package serverProto.activity {
 public class ProtoSignInQueryRsp {}
 public class ProtoSignInDoRsp {}
 public class ProtoSignInAwardRsp {}
 public class ProtoSignInAwardReq {public var boxId:uint;}
}
