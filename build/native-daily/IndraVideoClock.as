package flashlite.video {
    import flash.events.NetStatusEvent;
    import flash.events.TimerEvent;
    import flash.external.ExternalInterface;
    import flash.media.Video;
    import flash.net.NetStream;
    import flash.utils.Dictionary;
    import flash.utils.Timer;

    public final class IndraVideoClock {
        private static const CLIP:RegExp = /\/NarutoBeta11\.30Build301\/assets\/battle\/video\/DatongmuYintuoluoSSQL\.flv(?:\?.*)?$/;
        private static const clips:Dictionary = new Dictionary(true);

        public static function begin(stream:NetStream, video:Video, stockTimer:Timer, url:String, finish:Function):void {
            clear(stream);
            if (!CLIP.test(url)) return;
            const start:Number = new Date().time;
            var clip:Object = {timer:new Timer(180), stockTimer:stockTimer, done:false, reason:"native_complete",
                               start:start, progress:start, position:0, first:false, stalls:0};
            clips[stream] = clip;
            clip.ignoreTimeout = function(event:TimerEvent):void { event.stopImmediatePropagation(); };
            clip.status = function(event:NetStatusEvent):void {
                const code:String = event.info.code;
                if (code == "NetStream.Buffer.Empty" && clip.first) ++clip.stalls;
                if (code == "NetStream.Play.Stop" || code == "NetStream.Play.Failed" || code == "NetStream.Play.StreamNotFound") {
                    clip.reason = code;
                    finish();
                }
            };
            clip.poll = function(event:TimerEvent):void {
                const now:Number = new Date().time;
                if (stream.time > clip.position) {
                    clip.position = stream.time;
                    clip.progress = now;
                }
                if (!clip.first && video.videoWidth > 0 && clip.position > 0) {
                    clip.first = true;
                    log("first_frame ms=" + (now - start));
                }
                if (now - start >= 15000 || now - clip.progress >= (clip.first ? 4000 : 10000)) {
                    clip.reason = "wall_timeout";
                    finish();
                }
            };
            stockTimer.addEventListener(TimerEvent.TIMER, clip.ignoreTimeout, false, int.MAX_VALUE);
            stream.addEventListener(NetStatusEvent.NET_STATUS, clip.status, false, int.MAX_VALUE);
            clip.timer.addEventListener(TimerEvent.TIMER, clip.poll);
            clip.timer.start();
            log("requested");
        }

        public static function complete(stream:NetStream):Boolean {
            var clip:Object = clips[stream];
            if (!clip) return true;
            if (clip.done) return false;
            removeListeners(stream, clip);
            clip.done = true;
            log("finished reason=" + clip.reason + " ms=" + (new Date().time - clip.start) +
                " position=" + stream.time.toFixed(3) + " dropped=" + stream.info.droppedFrames + " stalls=" + clip.stalls);
            return true;
        }

        public static function clear(stream:NetStream):void {
            var clip:Object = clips[stream];
            if (clip && !clip.done) removeListeners(stream, clip);
            delete clips[stream];
        }

        private static function removeListeners(stream:NetStream, clip:Object):void {
            clip.timer.stop();
            clip.timer.removeEventListener(TimerEvent.TIMER, clip.poll);
            clip.stockTimer.removeEventListener(TimerEvent.TIMER, clip.ignoreTimeout);
            stream.removeEventListener(NetStatusEvent.NET_STATUS, clip.status);
            clip.poll = clip.status = clip.ignoreTimeout = null;
        }

        private static function log(message:String):void {
            try {
                if (ExternalInterface.available) ExternalInterface.call("console.log", "FLASHLITE_INDRA_VIDEO " + message);
            } catch (error:Error) {}
        }
    }
}
