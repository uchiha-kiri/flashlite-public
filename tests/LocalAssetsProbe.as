package {
    import flash.display.Sprite;
    import flash.events.Event;
    import flash.events.IOErrorEvent;
    import flash.events.SecurityErrorEvent;
    import flash.external.ExternalInterface;
    import flash.net.URLLoader;
    import flash.net.URLLoaderDataFormat;
    import flash.net.URLRequest;
    import flash.utils.ByteArray;

    // Self-authored regression fixture. It loads only the loopback URL supplied
    // by the test page; this is not a game SWF or a replacement game module.
    public class LocalAssetsProbe extends Sprite {
        private var loader:URLLoader = new URLLoader();
        private var token:String;

        public function LocalAssetsProbe() {
            token = String(loaderInfo.parameters.token);
            var asset:String = String(loaderInfo.parameters.asset);
            if (asset.indexOf("http://127.0.0.1:") != 0) {
                report(false, "", "Non-loopback URL rejected");
                return;
            }
            loader.dataFormat = URLLoaderDataFormat.BINARY;
            loader.addEventListener(Event.COMPLETE, loaded);
            loader.addEventListener(IOErrorEvent.IO_ERROR, failed);
            loader.addEventListener(SecurityErrorEvent.SECURITY_ERROR, failed);
            try { loader.load(new URLRequest(asset)); }
            catch (error:Error) { report(false, "", error.toString()); }
        }

        private function loaded(event:Event):void {
            var bytes:ByteArray = loader.data as ByteArray;
            if (!bytes || bytes.length > 4096) {
                report(false, "", "Unexpected fixture byte length");
                return;
            }
            bytes.position = 0;
            var hex:String = "";
            while (bytes.bytesAvailable) {
                var part:String = bytes.readUnsignedByte().toString(16);
                hex += part.length == 1 ? "0" + part : part;
            }
            report(true, hex, "");
        }

        private function failed(event:Event):void {
            report(false, "", event.toString());
        }

        private function report(ok:Boolean, hex:String, error:String):void {
            if (ExternalInterface.available)
                ExternalInterface.call("flashAssetResult", token, ok, hex, error);
        }
    }
}
