package {
    import flash.display.Sprite;
    import flash.events.NetStatusEvent;
    import flash.events.TimerEvent;
    import flash.external.ExternalInterface;
    import flash.media.SoundTransform;
    import flash.media.Video;
    import flash.net.NetConnection;
    import flash.net.NetStream;
    import flash.utils.Timer;
    import flash.utils.getTimer;

    public class IndraVideoProbe extends Sprite {
        private const connection:NetConnection = new NetConnection();
        private const video:Video = new Video(640, 360);
        private const timeoutTimer:Timer = new Timer(10000, 1);
        private var netStream:NetStream;
        private var duration:Number = 0;
        private var firstFrame:Boolean;

        public function IndraVideoProbe() {
            addChild(video);
            connection.connect(null);
            netStream = new NetStream(connection);
            netStream.client = this;
            netStream.soundTransform = new SoundTransform(0);
            netStream.addEventListener(NetStatusEvent.NET_STATUS, function(event:NetStatusEvent):void {
                report(event.info.code);
                if (event.info.code == "NetStream.Play.StreamNotFound") dipathCompleteEvent();
            });
            video.attachNetStream(netStream);
            addEventListener("enterFrame", function():void {
                if (!firstFrame && video.videoWidth > 0 && netStream.time > 0) {
                    firstFrame = true;
                    report("first_frame");
                }
            });
            timeoutTimer.addEventListener(TimerEvent.TIMER, function(event:TimerEvent):void {
                report("game_timeout");
                dipathCompleteEvent();
            });
            ExternalInterface.addCallback("playClip", play);
            ExternalInterface.addCallback("destroyClip", destroy);
            ExternalInterface.call("probeReady");
        }

        private function getVideoQualifiedUrl(path:String):String { return path; }

        private function play(path:String):void {
            path = getVideoQualifiedUrl(path);
            netStream.play(path);
            timeoutTimer.start();
            report("requested");
        }

        public function onMetaData(info:Object):void {
            duration = info.duration;
            timeoutTimer.delay = duration * 1000;
            report("metadata");
        }

        public function onPlayStatus(info:Object):void {
            report(info.code);
            if (info.code == "NetStream.Play.Complete") dipathCompleteEvent();
        }

        public function onCuePoint(info:Object):void {}
        public function onXMPData(info:Object):void {}

        private function dipathCompleteEvent():void {
            timeoutTimer.stop();
            report("closed");
            netStream.close();
        }

        private function destroy():void {
            timeoutTimer.stop();
            netStream.dispose();
        }

        private function report(event:String):void {
            ExternalInterface.call("probeEvent", event, getTimer(), netStream.time, netStream.bufferLength,
                                   netStream.info.droppedFrames, duration);
        }
    }
}
