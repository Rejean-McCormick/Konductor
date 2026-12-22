"""Optional container sandbox adapter; requires explicit installed/qualified runtime."""
from pathlib import Path
import os,subprocess,re,shutil
from konductor.contracts.errors import require,ErrorCode
class ContainerSandbox:
    def __init__(self,workspace,allowed_images,*,engine="docker",enabled=False):
        self.workspace=Path(workspace).resolve();self.images=set(allowed_images);self.engine=engine;self.enabled=enabled
    def run(self,request):
        require(self.enabled and self.engine in {"docker","podman"} and shutil.which(self.engine),ErrorCode.UNAUTHORIZED,"sandbox disabled or unavailable")
        image=request.get("image");argv=request.get("argv")
        require(image in self.images and bool(re.fullmatch(r"[^\s]+@sha256:[a-f0-9]{64}",image or "")),ErrorCode.UNAUTHORIZED,"image not pinned")
        require(isinstance(argv,list) and 0<len(argv)<=64 and all(isinstance(x,str) and len(x)<=4096 and "\0" not in x for x in argv),ErrorCode.INVALID_CONTRACT,"invalid argv")
        path=(self.workspace/request["relative_source"]).resolve()
        require(path.is_relative_to(self.workspace) and path.is_dir(),ErrorCode.UNAUTHORIZED,"source outside sandbox workspace")
        timeout=int(request.get("timeout_seconds",15));require(1<=timeout<=60,ErrorCode.INVALID_CONTRACT,"timeout bound")
        name="konductor-"+os.urandom(8).hex()
        args=[self.engine,"run","--rm","--pull","never","--name",name,"--network","none","--read-only","--cap-drop","ALL","--security-opt","no-new-privileges","--pids-limit","64","--ulimit","fsize=131072:131072","--memory","256m","--cpus","0.5","--user","65534:65534","--tmpfs","/tmp:rw,noexec,nosuid,size=32m","--mount",f"type=bind,source={path},target=/work,readonly","--workdir","/work",image,*argv]
        # Do not pass a host credential environment into the container; no env flags.
        try:
            from threading import Thread
            proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            buffers=[bytearray(),bytearray()]
            def drain(stream,buf):
                while chunk:=stream.read(8192):
                    if len(buf)<65536:buf.extend(chunk[:65536-len(buf)])
            threads=[Thread(target=drain,args=(stream,buf),daemon=True) for stream,buf in zip((proc.stdout,proc.stderr),buffers)]
            for t in threads:t.start()
            try:code=proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                proc.kill();proc.wait(timeout=5);raise
            finally:
                for t in threads:t.join(timeout=2)
            return {"status":"COMPLETED" if code==0 else "FAILED","exit_code":code,"stdout":buffers[0].decode(errors="replace"),"stderr":buffers[1].decode(errors="replace")}
        except subprocess.TimeoutExpired:
            subprocess.run([self.engine,"rm","-f",name],timeout=10,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            return {"status":"TIMEOUT"}
