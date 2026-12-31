package app.kmg.link;
import java.io.*;
import java.nio.file.*;
import javax.crypto.spec.*;
class Interop {
    public static void main(String[] args)throws Exception{
        SecretKeySpec key=new SecretKeySpec("ABCDEFGHIJKLMNOPQRSTUVWX".getBytes("US-ASCII"),"HmacSHA256");
        byte[] head=("KMG5"+new String(new char[48]).replace('\0','f')).getBytes("US-ASCII");
        String request="{\"op\":\"pair\",\"phone\":\"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\",\"seq\":1}";
        ByteArrayOutputStream tx=new ByteArrayOutputStream();
        if(args[0].equals("prepare")){
            try{Direct.exchange(new ByteArrayInputStream(head),tx,key,request);}catch(EOFException expected){}
            if(tx.size()<90)throw new Exception("no frame");
            Files.write(Paths.get(args[1],"request.bin"),tx.toByteArray());
        }else{
            String reply=Direct.exchange(new ByteArrayInputStream(Files.readAllBytes(Paths.get(args[1],"response.bin"))),tx,key,request);
            if(!reply.contains("one.json5")||!reply.contains("F6"))throw new Exception("missing scripts");
            if(!Direct.literal("2001:db8::24").contains(":"))throw new Exception("IPv6");
            for(String s:new String[]{"example.com","file:///tmp","localhost","127.0.0.1","0.0.0.0"}){
                try{Direct.literal(s);throw new Exception("accepted "+s);}catch(IOException expected){}
            }
            System.out.println("PASS Java -> Windows -> Java encrypted pairing/list + numeric IP validation");
        }
    }
}
