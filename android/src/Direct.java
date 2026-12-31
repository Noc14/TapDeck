package app.kmg.link;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import javax.crypto.*;
import javax.crypto.spec.*;

final class Direct {
    static String literal(String s)throws IOException{
        s=s.trim().replace('：',':').replace('。','.').replace(" ","").replace("\n","").replace("\r","");
        if(s.endsWith("]:48326"))s=s.substring(0,s.length()-6);
        if(s.matches("[0-9.]+:48326"))s=s.substring(0,s.length()-6);
        if(s.startsWith("[")&&s.endsWith("]"))s=s.substring(1,s.length()-1);
        boolean v6=s.indexOf(':')>=0&&s.matches("[0-9a-fA-F:]{2,45}");
        if(!v6){
            String[] p=s.split("\\.",-1);
            if(p.length!=4)throw new IOException("请填写电脑显示的 IPv6 或 IPv4 地址");
            for(String n:p)if(!n.matches("[0-9]{1,3}")||Integer.parseInt(n)>255)throw new IOException("电脑地址格式有误");
        }
        InetAddress ip=InetAddress.getByName(s);
        if(ip.isLoopbackAddress()||ip.isAnyLocalAddress()||ip.isMulticastAddress()||ip.isLinkLocalAddress())throw new IOException("请使用可达的电脑地址");
        return ip.getHostAddress();
    }
    static String exchange(InputStream in,OutputStream out,SecretKey key,String request)throws Exception{
        DataInputStream rx=new DataInputStream(in);
        DataOutputStream tx=new DataOutputStream(out);
        byte[] head=new byte[52];rx.readFully(head);
        String greeting=new String(head,StandardCharsets.US_ASCII);
        if(!greeting.matches("KMG5[0-9a-f]{48}"))throw new IOException("N07  此端口不是TapDeck 直连服务，请核对地址");
        if(request==null)return "电脑已响应";
        String nonce=greeting.substring(4);
        byte[] encoded=Wire.seal(key,"request/"+nonce,request).getBytes(StandardCharsets.US_ASCII);
        if(encoded.length>2200000)throw new IOException("脚本过大");
        tx.writeInt(encoded.length);tx.write(encoded);tx.flush();
        int n=rx.readInt();
        if(n<40||n>2200000)throw new IOException("收到无效回复");
        byte[] b=new byte[n];rx.readFully(b);
        byte[] raw=Base64.getDecoder().decode(b);
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE,new SecretKeySpec(Wire.derive(key,"reply/"+nonce),"AES"),new GCMParameterSpec(128,raw,0,12));
        return new String(cipher.doFinal(raw,12,raw.length-12),StandardCharsets.UTF_8);
    }
    static String call(String host,SecretKey key,String body)throws Exception{
        InetAddress ip=InetAddress.getByName(literal(host));
        boolean connected=false;
        try(Socket s=new Socket(Proxy.NO_PROXY)){
            s.setTcpNoDelay(true);
            s.connect(new InetSocketAddress(ip,48326),5500);
            connected=true;
            s.setSoTimeout(4200);
            return exchange(s.getInputStream(),s.getOutputStream(),key,body);
        }catch(EOFException e){
            throw new IOException("N06  已连到电脑，但连接提前结束。请核对配对码是否过期、是否绑定过别的手机。");
        }catch(SocketTimeoutException e){
            if(connected)throw new IOException("N08  已连接，但电脑回复超时。请刷新确认执行状态，避免重复运行。");
            throw new IOException("N04  连接超时。请确认电脑正在监听，并查看电脑端的入站计数。若计数不变，请检查地址及路由器、防火墙的 TCP 48326 入站规则。");
        }catch(SocketException e){
            if(connected)throw new IOException("N09  已连接，但会话中断。请核对配对信息并刷新状态。");
            String reason=String.valueOf(e.getMessage()).toUpperCase(Locale.ROOT);
            if(e instanceof NoRouteToHostException||reason.contains("UNREACH")||reason.contains("EADDRNOTAVAIL"))
                throw new IOException("N03  手机没有到该地址的可用路由，请更换网络或检查 IPv6 地址。");
            if(reason.contains("ETIMEDOUT"))throw new IOException("N04  连接超时，请检查电脑是否开启直连、IPv6 地址和 TCP 48326 入站规则。");
            if(reason.contains("REFUSED"))throw new IOException("N05  连接被拒绝。请保持电脑软件运行，点击「开启直连」，确认端口为 TCP 48326。");
            throw new IOException("N03  无法建立直连，请检查网络。"+(reason.contains("EPERM")||reason.contains("EACCES")?"请检查本应用的联网权限。":""));
        }
    }
}
