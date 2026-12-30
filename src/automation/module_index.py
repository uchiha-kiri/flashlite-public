"""AMF3 index reader for official resource manifests."""
import struct

class Reader:
    def __init__(self, data):
        self.b=data; self.p=0; self.strings=[]; self.objects=[]; self.traits=[]
    def take(self,n):
        b=self.b[self.p:self.p+n]
        if len(b)!=n:raise ValueError("truncated index")
        self.p+=n; return b
    def u(self):
        n=0
        for i in range(4):
            b=self.take(1)[0]
            if i==3: return (n<<8)|b
            n=(n<<7)|(b&127)
            if not b&128:return n
    def string(self):
        u=self.u()
        if not u&1:return self.strings[u>>1]
        s=self.take(u>>1).decode('utf8')
        if s:self.strings.append(s)
        return s
    def value(self):
        t=self.take(1)[0]
        if t in (0,1):return None
        if t in (2,3):return t==3
        if t==4:
            n=self.u();return n-(1<<29) if n&(1<<28) else n
        if t==5:return struct.unpack('>d',self.take(8))[0]
        if t==6:return self.string()
        u=self.u()
        if not u&1:return self.objects[u>>1]
        if t==17:
            self.take(1); obj={}; self.objects.append(obj)
            for _ in range(u>>1):
                k=self.value();obj[k]=self.value()
            return obj
        if t==10:
            if not u&2:trait=self.traits[u>>2]
            else:
                if u&4:raise ValueError('externalizable unsupported')
                name=self.string();trait=(name,bool(u&8),[self.string() for _ in range(u>>4)])
                self.traits.append(trait)
            obj={'_class':trait[0]};self.objects.append(obj)
            for k in trait[2]:obj[k]=self.value()
            if trait[1]:
                while True:
                    k=self.string()
                    if not k:break
                    obj[k]=self.value()
            return obj
        raise ValueError((t,self.p))
