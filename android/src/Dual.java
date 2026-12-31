package app.kmg.link;
import java.io.*;
import java.net.*;
import java.nio.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.atomic.AtomicLong;
import javax.crypto.*;
import javax.crypto.spec.*;

final class Dual {
    static final int PORT=48327,BLOCK=1080,LIMIT=2048;
    static final int MAGIC=0x4b473532;
    static volatile DatagramSocket live;
    static final AtomicLong stopAt=new AtomicLong();
    static final Object lock=new Object();
    final SecretKey key;
    final Mac mac;
    final byte[] id=Wire.random(16);
    byte[] request;
    int reqN,received;
    boolean[] ack;
    String nonce;
    byte[][] reply;
    Dual(SecretKey key)throws Exception{
        this.key=key;
        mac=Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(Wire.derive(key,"dual52/packet"),"HmacSHA256"));
    }
    byte[] frame(char kind,int i,int count,byte[] data){
        ByteBuffer b=ByteBuffer.allocate(41+data.length);
        b.putInt(MAGIC).put((byte)kind).put(id).putShort((short)i).putShort((short)count).put(data);
        mac.update(b.array(),0,b.position());b.put(mac.doFinal(),0,16);
        return b.array();
    }
    byte[] hello(){return frame('H',0,1,new byte[0]);}
    byte[] part(int i){
        return frame('D',i,reqN,Arrays.copyOfRange(request,i*BLOCK,Math.min(request.length,(i+1)*BLOCK)));
    }
    byte[] missing(){
        byte[] data=new byte[(reply.length+7)/8];
        for(int i=0;i<reply.length;i++)if(reply[i]==null)data[i/8]|=1<<(i%8);
        return frame('N',0,1,data);
    }
    char feed(byte[] packet,String msg)throws Exception{
        int n=packet.length;
        if(n<41||n>BLOCK+41)return 0;
        ByteBuffer b=ByteBuffer.wrap(packet);
        if(b.getInt()!=MAGIC)return 0;
        char kind=(char)b.get();
        byte[] ref=new byte[16];b.get(ref);
        if(!Arrays.equals(id,ref))return 0;
        mac.update(packet,0,n-16);
        if(!MessageDigest.isEqual(Arrays.copyOf(mac.doFinal(),16),Arrays.copyOfRange(packet,n-16,n)))return 0;
        int i=b.getShort()&65535,total=b.getShort()&65535;
        if(i>=total||total>LIMIT)return 0;
        byte[] data=Arrays.copyOfRange(packet,25,n-16);
        if(kind=='C'&&nonce==null&&data.length==48){
            String candidate=new String(data,StandardCharsets.US_ASCII);
            if(!candidate.matches("[a-f0-9]{48}"))return 0;
            nonce=candidate;
            if(msg!=null){
                request=Wire.seal(key,"dual52/request/"+nonce,msg).getBytes(StandardCharsets.US_ASCII);
                if(request.length>2200000)throw new IOException("脚本过大");
                reqN=(request.length+BLOCK-1)/BLOCK;ack=new boolean[reqN];
            }
            return 'C';
        }
        if(request==null)return 0;
        if(kind=='A'&&total==reqN){ack[i]=true;return 'A';}
        if(kind=='R'&&data.length!=0){
            if(reply==null)reply=new byte[total][];
            if(reply.length!=total||reply[i]!=null)return 0;
            reply[i]=data;received++;return 'R';
        }
        return 0;
    }
    String open()throws Exception{
        ByteArrayOutputStream joined=new ByteArrayOutputStream();
        for(byte[] chunk:reply)joined.write(chunk);
        byte[] raw=Base64.getDecoder().decode(joined.toByteArray());
        Cipher c=Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.DECRYPT_MODE,new SecretKeySpec(Wire.derive(key,"dual52/reply/"+nonce),"AES"),new GCMParameterSpec(128,raw,0,12));
        return new String(c.doFinal(raw,12,raw.length-12),StandardCharsets.UTF_8);
    }
    static InetAddress gua(String s)throws IOException{
        if(s==null||s.isEmpty())throw new IOException("U01  当前网络没有可用的公网 IPv6。");
        InetAddress ip=InetAddress.getByName(Direct.literal(s));
        if(!(ip instanceof Inet6Address)||(ip.getAddress()[0]&224)!=32)throw new IOException("U01  双向模式需要两端的公网 IPv6。");
        return ip;
    }
    static String call(String host,String source,SecretKey key,String msg,long seq,boolean stop)throws Exception{
        if(stop){
            stopAt.accumulateAndGet(seq,Math::max);
            DatagramSocket current=live;
            if(current!=null)current.close();
        }
        synchronized(lock){
            if(seq>0&&seq<stopAt.get())throw new IOException("旧请求已取消");
            InetAddress peer=gua(host),local=gua(source);
            if(peer.equals(local))throw new IOException("电脑地址不能填写手机自己的地址");
            try(DatagramSocket s=new DatagramSocket(null)){
                live=s;
                s.setReuseAddress(false);
                s.setReceiveBufferSize(1024*1024);
                s.bind(new InetSocketAddress(local,PORT));
                s.connect(new InetSocketAddress(peer,PORT));
                return new Dual(key).run(s,msg);
            }catch(BindException ex){throw new IOException("U02  手机地址已变化或端口正忙，请刷新手机地址。");}
            catch(SocketException ex){throw new IOException("U03  网络不可用或操作已取消，请检查手机 IPv6。");}
            finally{live=null;}
        }
    }
    static void put(DatagramSocket s,byte[] data)throws IOException{
        DatagramPacket p=new DatagramPacket(data,data.length,s.getRemoteSocketAddress());
        try{s.send(p);}catch(PortUnreachableException ignored){}
    }
    static long now(){return System.nanoTime()/1000000;}
    String run(DatagramSocket s,String msg)throws Exception{
        long end=now()+5200,resend=0;
        byte[] buf=new byte[1280];
        DatagramPacket datagram=new DatagramPacket(buf,buf.length);
        int tries=0;
        while(now()<end){
            if(now()>=resend){
                if(nonce==null)put(s,hello());
                else if(reply!=null)put(s,missing());
                else{
                    int sent=0;
                    for(int i=0;i<reqN;i++)if(!ack[i]){
                        put(s,part(i));
                        if(++sent%16==0)Thread.sleep(9);
                    }
                    if(sent==0)put(s,part(reqN-1));
                }
                resend=now()+(nonce==null?420:Math.min(1300,410+100*tries++));
            }
            s.setSoTimeout((int)Math.max(1,Math.min(end,resend)-now()));
            datagram.setLength(buf.length);
            try{s.receive(datagram);}
            catch(SocketTimeoutException ex){continue;}
            catch(PortUnreachableException ex){Thread.sleep(35);continue;}
            char event=feed(Arrays.copyOf(buf,datagram.getLength()),msg);
            if(event=='C'){
                if(msg==null)return "双向直连验证成功";
                end=now()+(reqN>64?11500:6000);
                resend=0;
            }else if(event=='R'){
                if(received==reply.length)return open();
                if(received==1&&reply.length>64)end=now()+11000;
                resend=now()+340;
            }
        }
        if(nonce==null)throw new IOException("U04  没收到电脑验证回复。核对电脑已选双向模式，手机地址与电脑填写的一致，连接码仍有效。两端网络均需允许 IPv6 UDP 48327。");
        throw new IOException("U05  已验证电脑，但回复不完整。请刷新状态再决定是否重试。");
    }
}
