package app.kmg.link;
import android.app.*;
import android.appwidget.*;
import android.content.*;
import android.graphics.*;
import android.os.*;
import android.widget.*;
import org.json.*;

public class Digits extends AppWidgetProvider {
    static final String PIN="app.kmg.link.PIN";
    static final String RUN="app.kmg.link.RUN";
    static int[] ids(Context c){return AppWidgetManager.getInstance(c).getAppWidgetIds(new ComponentName(c,Digits.class));}
    static int number(Context c,int id){return Link.prefs(c).getInt("w"+id,0);}
    static void refresh(Context c){for(int id:ids(c))update(c,id);}
    static void assign(Context c,int id,int n){
        for(int found:ids(c))if(found==id){
            Link.prefs(c).edit().putInt("w"+id,n).apply();update(c,id);return;
        }
    }
    static Bitmap icon(String text,boolean ready){
        Bitmap b=Bitmap.createBitmap(160,160,Bitmap.Config.ARGB_8888);
        Canvas g=new Canvas(b);
        Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setColor(ready?0xff65e1c2:0xff293440);
        g.drawRoundRect(5,5,155,155,42,42,p);
        p.setColor(ready?0xff0b2422:0xffa5b6c7);
        p.setTypeface(Typeface.create("sans-serif",Typeface.BOLD));
        p.setTextSize(text.length()>1?83:99);p.setTextAlign(Paint.Align.CENTER);
        g.drawText(text,80,80-(p.ascent()+p.descent())/2,p);
        return b;
    }
    static void update(Context c,int id){
        int n=number(c,id);
        JSONObject entry=Link.find(c,Link.prefs(c).getString("n"+n,""));
        boolean ready=n>0&&entry!=null&&!entry.optBoolean("empty");
        RemoteViews views=new RemoteViews(c.getPackageName(),R.layout.digit);
        views.setImageViewBitmap(R.id.number,icon(n==0?"+":String.valueOf(n),ready));
        views.setContentDescription(R.id.number,ready?"运行 "+entry.optString("name"):"设置数字键");
        int flags=PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT;
        PendingIntent pi=ready?
            PendingIntent.getBroadcast(c,id,new Intent(c,Tap.class).setAction(RUN).putExtra("wid",id),flags):
            PendingIntent.getActivity(c,id,new Intent(c,MainActivity.class).setAction("app.kmg.link.SET").putExtra("wid",id).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_SINGLE_TOP),flags);
        views.setOnClickPendingIntent(R.id.tile,pi);
        AppWidgetManager.getInstance(c).updateAppWidget(id,views);
    }
    public void onUpdate(Context c,AppWidgetManager m,int[] all){for(int id:all)update(c,id);}
    public void onDeleted(Context c,int[] all){
        SharedPreferences.Editor ed=Link.prefs(c).edit();
        for(int id:all)ed.remove("w"+id);
        ed.apply();
    }
    static boolean pin(Context c,int n){
        AppWidgetManager m=AppWidgetManager.getInstance(c);
        if(!m.isRequestPinAppWidgetSupported())return false;
        Intent result=new Intent(c,Tap.class).setAction(PIN).putExtra("digit",n);
        int flags=PendingIntent.FLAG_UPDATE_CURRENT|(Build.VERSION.SDK_INT>=31?PendingIntent.FLAG_MUTABLE:0);
        PendingIntent pi=PendingIntent.getBroadcast(c,90000+n,result,flags);
        return m.requestPinAppWidget(new ComponentName(c,Digits.class),null,pi);
    }
}
