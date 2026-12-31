package app.kmg.link;
import java.io.*;
import java.util.*;
import javax.crypto.spec.SecretKeySpec;
public class DualCheck {
    static final BufferedReader input=new BufferedReader(new InputStreamReader(System.in));
    static void send(byte[] pkt){System.out.println(Base64.getEncoder().encodeToString(pkt));}
    static byte[] read()throws Exception{return Base64.getDecoder().decode(input.readLine());}
    static void check(boolean yes){if(!yes)throw new AssertionError();}
    public static void main(String[] args)throws Exception{
        Dual d=new Dual(new SecretKeySpec("ABCDEFGHIJKLMNOPQRSTUVWX".getBytes("US-ASCII"),"HmacSHA256"));
        String msg="{\"op\":\"run\",\"phone\":\""+"a".repeat(32)+"\",\"seq\":1,\"dummy\":\""+"X".repeat(4000)+"\"}";
        send(d.hello());
        byte[] challenge=read(),bad=challenge.clone();
        bad[34]^=1;
        check(d.feed(bad,msg)==0);
        check(d.feed(challenge,msg)=='C');
        for(int i=0;i<d.reqN;i++)send(d.part(i));
        System.out.println("END");
        check(d.feed(read(),msg)=='A');
        check(d.feed(read(),msg)=='R');
        check(d.feed(read(),msg)=='R');
        check(d.feed(read(),msg)==0);
        send(d.missing());
        while(d.received<d.reply.length)check(d.feed(read(),msg)=='R');
        check(d.open().equals("{\"ok\":true,\"pad\":\""+"中".repeat(1600)+"\"}"));
        System.out.println("PASS");
    }
}
