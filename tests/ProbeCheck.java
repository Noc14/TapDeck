package app.kmg.link;
import java.io.*;
class ProbeCheck {
    public static void main(String[] args)throws Exception{
        ByteArrayOutputStream response=new ByteArrayOutputStream();
        byte[] hello=("KMG5"+new String(new char[48]).replace('\0','7')).getBytes("US-ASCII");
        Direct.exchange(new ByteArrayInputStream(hello),response,null,null);
        if(response.size()!=0)throw new Exception("Unexpected payload");
        hello[0]='X';
        try{Direct.exchange(new ByteArrayInputStream(hello),response,null,null);throw new Exception("Wrong greeting accepted");}
        catch(IOException expected){if(!expected.getMessage().startsWith("N07"))throw expected;}
        if(!Direct.literal("[2001:db8::33]:48326").equals(Direct.literal("2001：db8：：33")))throw new Exception("IPv6 input");
        if(!Direct.literal("192.168.23.123:48326").equals("192.168.23.123"))throw new Exception("IPv4 input");
        System.out.println("PASS. IP normalization and zero-payload Android probe");
    }
}
