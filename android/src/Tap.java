package app.kmg.link;
import android.content.*;
import android.appwidget.AppWidgetManager;
import android.app.KeyguardManager;
import android.widget.Toast;
import org.json.JSONObject;
public class Tap extends BroadcastReceiver {
    public void onReceive(Context c,Intent intent){
        if(Digits.PIN.equals(intent.getAction())){
            int n=intent.getIntExtra("digit",0);
            if(n>=1&&n<=99)Digits.assign(c,intent.getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID,-1),n);
            return;
        }
        if(!Digits.RUN.equals(intent.getAction())||c.getSystemService(KeyguardManager.class).isDeviceLocked())return;
        int widget=intent.getIntExtra("wid",-1),n=Digits.number(c,widget);
        if(n==0)return;
        String script=Link.prefs(c).getString("n"+n,"");
        JSONObject row=Link.find(c,script);
        if(row==null||row.optBoolean("empty")){Digits.update(c,widget);return;}
        String name=row.optString("name");
        PendingResult pending=goAsync();
        Link.call(c,"run",script,(err,resp)->{
            try{Toast.makeText(c,err==null?"已发送 · "+name:err,Toast.LENGTH_SHORT).show();}
            finally{pending.finish();}
        });
    }
}
