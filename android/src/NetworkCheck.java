package app.kmg.link;

import android.content.Context;
import android.net.*;
import java.net.*;
import java.io.IOException;

final class NetworkCheck {
    String phoneIP="";
    String type="当前网络";
    boolean known,cell,ipv6,hasNetwork=true;
    NetworkCheck(Context app){
        try{
            ConnectivityManager m=(ConnectivityManager)app.getSystemService(Context.CONNECTIVITY_SERVICE);
            Network n=m.getActiveNetwork();
            if(n==null){hasNetwork=false;return;}
            NetworkCapabilities c=m.getNetworkCapabilities(n);
            LinkProperties p=m.getLinkProperties(n);
            if(c!=null){
                cell=c.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR);
                if(c.hasTransport(NetworkCapabilities.TRANSPORT_VPN))type="VPN";
                else if(cell)type="移动数据";
                else if(c.hasTransport(NetworkCapabilities.TRANSPORT_WIFI))type="Wi-Fi";
            }
            if(p!=null){
                known=true;
                for(LinkAddress l:p.getLinkAddresses()){
                    InetAddress ip=l.getAddress();
                    if(ip instanceof Inet6Address && (ip.getAddress()[0]&0xe0)==0x20){
                        ipv6=true;
                        if(phoneIP.isEmpty())phoneIP=ip.getHostAddress().split("%")[0];
                    }
                }
            }
        }catch(Exception ignored){}
    }
    String label(){
        if(!hasNetwork)return "未检测到活动网络";
        return type+"  ·  "+(!known?"IPv6 状态未知":ipv6?"有公网 IPv6 地址":"未检测到公网 IPv6");
    }
    void check(String host)throws IOException{
        if(!hasNetwork)throw new IOException("N00  手机未联网，请打开移动数据或 Wi-Fi。");
        InetAddress target=InetAddress.getByName(Direct.literal(host));
        if(cell&&target instanceof Inet4Address&&target.isSiteLocalAddress())
            throw new IOException("N02  移动数据无法直连电脑内网 IPv4。请在电脑下拉框选择「公网 IPv6」并重新复制连接码。");
    }
    String describe(String host,String msg){
        if(msg==null)return "连接失败，请重新检查地址。";
        if(host!=null&&host.contains(":")&&known&&!ipv6&&(msg.startsWith("N03")||msg.startsWith("N04")||msg.startsWith("N05")))
            return "N01  "+type+"未检测到公网 IPv6，无法连接这个 IPv6 地址。请换支持 IPv6 的网络，或用已映射的公网 IPv4。";
        return msg;
    }
}
