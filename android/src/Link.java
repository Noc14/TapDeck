package app.kmg.link;
import android.content.*;
import android.os.*;
import android.security.keystore.*;
import java.security.KeyStore;
import java.net.*;
import java.util.concurrent.*;
import java.nio.charset.StandardCharsets;
import javax.crypto.*;
import javax.crypto.spec.SecretKeySpec;
import org.json.*;

final class Link {
    static final String ALIAS="kmg_link_direct_v5";
    static final ExecutorService queue=Executors.newSingleThreadExecutor();
    static final ExecutorService urgent=Executors.newSingleThreadExecutor();
    static final Handler ui=new Handler(Looper.getMainLooper());
    static SharedPreferences prefs(Context c){return c.getSharedPreferences("link",Context.MODE_PRIVATE);}
    static JSONArray items(Context c){
        try{return new JSONArray(prefs(c).getString("scripts","[]"));}catch(Exception e){return new JSONArray();}
    }
    static JSONObject find(Context c,String id){
        JSONArray a=items(c);
        for(int i=0;i<a.length();i++)if(a.optJSONObject(i).optString("id").equals(id))return a.optJSONObject(i);
        return null;
    }
    interface Callback {void finish(String err,JSONObject result);}
    static KeyStore store()throws Exception{
        KeyStore ks=KeyStore.getInstance("AndroidKeyStore");ks.load(null);return ks;
    }
    private static synchronized long nextSequence(SharedPreferences p,long now){
        long seq=Math.max(now,p.getLong("seq",0)+1);
        p.edit().putLong("seq",seq).apply();
        return seq;
    }
    static void call(Context c,String op,String id,Callback cb){send(c,op,id,null,null,null,cb);}
    static void send(Context c,String op,String id,String address,String secret,JSONObject edit,Callback cb){
        final Context app=c.getApplicationContext();
        final long started=SystemClock.elapsedRealtime();
        final long issued=System.currentTimeMillis();
        final long seq=nextSequence(prefs(app),issued);
        ("stop".equals(op)?urgent:queue).execute(()->{
            try{
                if(SystemClock.elapsedRealtime()-started>2500)throw new java.io.IOException("请求已过期，请重试");
                SharedPreferences p=prefs(app);
                boolean pairing="pair".equals(op);
                boolean dual=pairing?address.startsWith("dual|"):p.getBoolean("dual52",false);
                String host=pairing?Direct.literal(dual?address.substring(5):address):p.getString("direct5","");
                if(host.isEmpty())throw new java.io.IOException("请先在TapDeck中配对电脑");
                KeyStore ks=store();
                SecretKey key=pairing?new SecretKeySpec(secret.getBytes(StandardCharsets.US_ASCII),"HmacSHA256"):(SecretKey)ks.getKey(ALIAS,null);
                if(key==null)throw new java.io.IOException("配对凭证失效，请重新配对");
                String phone=p.getString("phone",null);
                if(phone==null){
                    phone=Wire.hex(Wire.random(16));
                    if(!p.edit().putString("phone",phone).commit())throw new java.io.IOException("手机无法保存配对信息");
                }
                JSONObject msg=new JSONObject().put("op",op).put("time",issued).put("seq",seq).put("phone",phone);
                if(id!=null)msg.put("id",id);
                if(edit!=null)msg.put("revision",edit.getString("revision")).put("steps",edit.getJSONArray("steps"));
                NetworkCheck nc=new NetworkCheck(app);
                nc.check(host);
                JSONObject result;
                try{
                    if(dual&&!pairing&&!nc.phoneIP.equals(p.getString("mobile52","")))
                        throw new java.io.IOException("手机 IPv6 已更新，请在设置复制新地址给电脑，电脑重新开启双向后刷新。");
                    result=new JSONObject(dual?Dual.call(host,nc.phoneIP,key,msg.toString(),seq,"stop".equals(op)):Direct.call(host,key,msg.toString()));
                }
                catch(java.io.IOException problem){throw new java.io.IOException(nc.describe(host,problem.getMessage()));}
                if(result.has("error"))throw new java.io.IOException(result.getString("error"));
                if(op.equals("read")||op.equals("save")){
                    if(op.equals("save")){
                        JSONArray rows=items(app);
                        for(int i=0;i<rows.length();i++){
                            JSONObject item=rows.getJSONObject(i);
                            if(id.equals(item.optString("id")))item.put("empty",result.getJSONArray("steps").length()==0);
                        }
                        p.edit().putString("scripts",rows.toString()).remove("lastSync").apply();
                        ui.post(()->Digits.refresh(app));
                    }
                    ui.post(()->cb.finish(null,result));return;
                }
                JSONArray a=result.getJSONArray("scripts");
                for(int j=0;j<a.length();j++){JSONObject r=a.getJSONObject(j); r.getString("id");r.getString("name");}
                if(pairing){
                    ks.setEntry(ALIAS,new KeyStore.SecretKeyEntry(key),
                        new KeyProtection.Builder(KeyProperties.PURPOSE_SIGN|KeyProperties.PURPOSE_VERIFY).setDigests(KeyProperties.DIGEST_SHA256).build());
                }
                SharedPreferences.Editor ed=p.edit();

                if(pairing)ed.putBoolean("dual52",dual).putString("mobile52",dual?nc.phoneIP:"");
                if(pairing&&!result.optString("computer","").equals(p.getString("computer",""))){
                    for(int i=1;i<=99;i++)ed.remove("n"+i);
                }
                ed.putLong("lastSync",System.currentTimeMillis()).remove("host").putString("direct5",host).putString("computer",result.optString("computer","我的电脑"))
                  .putString("status",result.optString("status")).putString("scripts",a.toString()).apply();
                ui.post(()->{Digits.refresh(app);cb.finish(null,result);});
            }catch(Exception e){
                String error=(e instanceof SocketTimeoutException||e instanceof SocketException||e instanceof UnknownHostException)
                    ? "N03  地址或网络不可用，请检查电脑地址并使用「测试直连」"
                    : e instanceof java.io.IOException?e.getMessage():"配对或通信失败，请检查电脑端";
                ui.post(()->cb.finish(error==null?"连接失败":error,null));
            }
        });
    }
    static void forget(Context c,Runnable done){
        SharedPreferences p=prefs(c);
        queue.execute(()->{
            try{store().deleteEntry(ALIAS);store().deleteEntry("kmg_link_phone_v3");store().deleteEntry("kmg_link_relay_v4");}catch(Exception ignored){}
            SharedPreferences.Editor ed=p.edit().remove("dual52").remove("mobile52").remove("direct5").remove("lastSync").remove("host").remove("computer").remove("status").remove("scripts");
            for(int i=1;i<=99;i++)ed.remove("n"+i);
            ed.apply();
            ui.post(()->{Digits.refresh(c);done.run();});
        });
    }
}
