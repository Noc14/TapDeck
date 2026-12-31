package app.kmg.link;
import java.io.*;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.*;
import javax.crypto.*;
import javax.crypto.spec.*;

final class Wire {
    static final SecureRandom RNG=new SecureRandom();
    static byte[] random(int n){byte[] v=new byte[n];RNG.nextBytes(v);return v;}
    static String hex(byte[] b){
        StringBuilder s=new StringBuilder();
        for(byte v:b)s.append(Integer.toHexString(256+(v&255)).substring(1));
        return s.toString();
    }
    static byte[] derive(SecretKey key,String label)throws Exception{
        Mac h=Mac.getInstance("HmacSHA256");h.init(key);
        return h.doFinal(("KMG5/"+label).getBytes(StandardCharsets.US_ASCII));
    }
    static String seal(SecretKey key,String label,String request)throws Exception{
        Cipher aes=Cipher.getInstance("AES/GCM/NoPadding");
        byte[] nonce=random(12);
        aes.init(Cipher.ENCRYPT_MODE,new SecretKeySpec(derive(key,label),"AES"),new GCMParameterSpec(128,nonce));
        byte[] body=aes.doFinal(request.getBytes(StandardCharsets.UTF_8));
        return Base64.getEncoder().encodeToString(ByteBuffer.allocate(12+body.length).put(nonce).put(body).array());
    }
}
