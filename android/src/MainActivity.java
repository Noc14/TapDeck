package app.kmg.link;

import android.app.*;
import android.appwidget.*;
import android.content.*;
import android.content.pm.*;
import android.graphics.*;
import android.graphics.drawable.*;
import android.os.*;
import android.text.*;
import android.view.*;
import android.view.inputmethod.InputMethodManager;
import android.widget.*;
import android.net.Uri;
import android.provider.OpenableColumns;
import android.system.*;
import java.io.*;
import java.util.*;
import org.json.*;

public class MainActivity extends Activity {
    static final int MINT=0xff65e1c2,INK=0xffe8eff6,MUTE=0xffa5b6c7,FAINT=0xff354351,
      BG=0xff101419,PANEL=0xff19212a,ICE=0xff1b3936,GREEN=0xff7eebca,RED=0xffff96a1;
    final int[] icons={R.drawable.ic_remote,R.drawable.ic_calc,R.drawable.ic_calendar,R.drawable.ic_folder,R.drawable.ic_memo,R.drawable.ic_clock};
    final String[] labels={"TapDeck","计算器","日历","文件夹","便签","时钟"};
    SharedPreferences p;
    LinearLayout root,body,nav;
    ScrollView scroller;
    EditText pass,address;
    CheckBox mode;
    TextView myIP;
    boolean useDual(){return paired()?p.getBoolean("dual52",false):mode!=null&&mode.isChecked();}
    void mobilePanel(LinearLayout box){
        add(box,text("本机 IPv6  ·  复制到电脑的「手机地址」",13,MINT,true),10);
        myIP=add(box,text("",14,INK,false),6);
        myIP.setTextIsSelectable(true);
        myIP.setTypeface(Typeface.MONOSPACE);
        showIP();
        add(box,btn("复制手机地址",ICE,MINT,()->{
            String ip=new NetworkCheck(this).phoneIP;showIP();
            if(ip.isEmpty()){toast("当前网络没有可用的公网 IPv6");return;}
            getSystemService(android.content.ClipboardManager.class).setPrimaryClip(ClipData.newPlainText("IPv6",ip));
            if(paired())p.edit().putString("mobile52",ip).apply();
            toast("已复制，请粘贴到电脑并开启双向直连");
        }),9);
    }
    void showIP(){
        if(myIP==null)return;
        String v=new NetworkCheck(this).phoneIP;
        myIP.setText(v.isEmpty()?"未获取公网 IPv6，请检查手机网络":v);
    }
    int page=0,chooseWidget=-1;
    boolean online=false,pending=false;
    String error="";
    int dp(int n){return Math.round(getResources().getDisplayMetrics().density*n);}
    LinearLayout box(boolean across){
        LinearLayout v=new LinearLayout(this);v.setOrientation(across?LinearLayout.HORIZONTAL:LinearLayout.VERTICAL);
        if(across)v.setGravity(Gravity.CENTER_VERTICAL);return v;
    }
    GradientDrawable bg(int c,int radius){
        GradientDrawable g=new GradientDrawable();g.setColor(c);g.setCornerRadius(dp(radius));return g;
    }
    void pad(View v,int x,int y){v.setPadding(dp(x),dp(y),dp(x),dp(y));}
    LinearLayout.LayoutParams lp(int w,int h,int top){
        LinearLayout.LayoutParams q=new LinearLayout.LayoutParams(w,h);q.topMargin=dp(top);return q;
    }
    <T extends View>T add(LinearLayout v,T t,int top){v.addView(t,lp(-1,-2,top));return t;}
    void grow(LinearLayout v,View t,int h,int left){
        LinearLayout.LayoutParams q=new LinearLayout.LayoutParams(0,h,1);q.leftMargin=dp(left);v.addView(t,q);
    }
    TextView text(String s,int size,int c,boolean bold){
        TextView v=new TextView(this);v.setText(s);v.setTextSize(size);v.setTextColor(c);
        v.setTypeface(Typeface.create(bold?"sans-serif-medium":"sans-serif",Typeface.NORMAL));
        v.setIncludeFontPadding(false);v.setLineSpacing(dp(3),1f);return v;
    }
    TextView note(LinearLayout v,String s,int top){return add(v,text(s,14,MUTE,false),top);}
    TextView btn(String s,int color,int ink,Runnable run){
        TextView t=text(s,15,ink,true);t.setGravity(Gravity.CENTER);pad(t,12,9);t.setMinHeight(dp(44));
        t.setBackground(new RippleDrawable(android.content.res.ColorStateList.valueOf(0x3865e1c2),bg(color,10),null));
        t.setOnClickListener(v->run.run());t.setFocusable(true);return t;
    }
    LinearLayout card(int top){LinearLayout c=add(body,box(false),top);c.setBackground(bg(PANEL,14));pad(c,17,17);return c;}
    void heading(String s){add(body,text(s,18,INK,true),23);}
    void toast(String s){Toast.makeText(this,s,Toast.LENGTH_SHORT).show();}
    boolean paired(){return p.contains("direct5");}
    public void onCreate(Bundle saved){
        super.onCreate(saved);
        p=Link.prefs(this);
        online=p.contains("direct5")&&System.currentTimeMillis()-p.getLong("lastSync",0)<15000;
        root=box(false);root.setBackgroundColor(BG);
        if(Build.VERSION.SDK_INT>=30){
            getWindow().setDecorFitsSystemWindows(false);
            root.setOnApplyWindowInsetsListener((v,in)->{
                Insets b=in.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());
                v.setPadding(b.left,b.top,b.right,b.bottom);return in;
            });
        }
        setContentView(root);
        scroller=new ScrollView(this);scroller.setVerticalScrollBarEnabled(false);
        body=box(false);body.setPadding(dp(19),dp(22),dp(19),dp(28));
        scroller.addView(body,new ScrollView.LayoutParams(-1,-2));
        root.addView(scroller,new LinearLayout.LayoutParams(-1,0,1));
        nav=add(root,box(true),0);nav.setBackgroundColor(PANEL);pad(nav,12,10);
        if(saved!=null)page=saved.getInt("page",0);
        handle(getIntent());render();
    }
    public void onSaveInstanceState(Bundle b){super.onSaveInstanceState(b);b.putInt("page",page);}
    protected void onNewIntent(Intent i){super.onNewIntent(i);setIntent(i);handle(i);render();}
    void handle(Intent i){
        if("app.kmg.link.SET".equals(i.getAction())){
            int wid=i.getIntExtra("wid",-1);
            for(int id:Digits.ids(this))if(id==wid){chooseWidget=id;page=paired()?1:0;}
            i.removeExtra("wid");
        }
    }
    protected void onResume(){
        super.onResume();showIP();
        if(paired()&&!pending&&page==0&&System.currentTimeMillis()-p.getLong("lastSync",0)>15000)sync("list",null);
        if(page==1)render();
    }
    void go(int n){
        getSystemService(InputMethodManager.class).hideSoftInputFromWindow(root.getWindowToken(),0);
        page=n;scroller.scrollTo(0,0);render();
        if(n==0&&paired())sync("list",null);
    }
    void render(){
        if(isFinishing()||isDestroyed())return;
        int oldY=scroller.getScrollY();
        body.removeAllViews();nav.removeAllViews();
        String[] tabs={"脚本","数字键","设置"};
        for(int i=0;i<3;i++){
            int tab=i;
            TextView t=btn(tabs[i],page==i?ICE:PANEL,page==i?MINT:MUTE,()->go(tab));
            grow(nav,t,-2,i==0?0:5);
        }
        LinearLayout brand=add(body,box(true),0);
        TextView mark=text(">_",12,PANEL,true);mark.setGravity(Gravity.CENTER);mark.setBackground(bg(MINT,8));
        brand.addView(mark,dp(25),dp(25));
        TextView tiny=text("TAPDECK    /    MOBILE",11,MINT,true);tiny.setLetterSpacing(.1f);
        grow(brand,tiny,-2,9);
        if(paired()&&page==0)brand.addView(btn(pending?"同步中":"刷新",ICE,MINT,()->sync("list",null)));
        add(body,text(new String[]{"电脑脚本","桌面数字键","设置"}[page],29,INK,true),15);
        if(page==0){
            if(paired())home();else pairForm();
        }else if(page==1)widgets();
        else settings();
        if(oldY>0)scroller.post(()->{if(!isFinishing())scroller.scrollTo(0,oldY);});
    }
    EditText input(LinearLayout parent,String hint){
        EditText v=add(parent,new EditText(this),8);pad(v,13,12);v.setBackground(bg(BG,12));
        v.setTextColor(INK);v.setTextSize(16);v.setHint(hint);v.setHintTextColor(0xff78899f);
        v.setSingleLine(true);v.setMinHeight(dp(49));return v;
    }
    void showResult(String title,String message){
        if(!isFinishing()&&!isDestroyed())new AlertDialog.Builder(this).setTitle(title)
            .setMessage(new NetworkCheck(this).label()+"\n\n"+message).setPositiveButton("知道了",null).show();
    }
    void probe(String raw){
        if(pending){toast("请等待上次连接结束");return;}
        if(raw==null||raw.trim().isEmpty()){toast("请先填电脑地址或粘贴连接码");return;}
        String[] rawParts=raw.trim().split("[|]",-1);
        final String ip=rawParts.length==3?rawParts[1]:raw.trim();
        final boolean both=useDual();
        final boolean known=paired();
        final String secret=known?"":pass.getText().toString().toUpperCase(Locale.ROOT).replaceAll("[\\s-]","");
        if(both&&!known&&!secret.matches("[A-Z2-7]{24}")){toast("双向测试请先粘贴电脑完整连接码");return;}
        pending=true;
        toast("正在测试直连…");
        Link.queue.execute(()->{
            NetworkCheck nc=new NetworkCheck(getApplicationContext());
            try{
                nc.check(ip);
                long start=SystemClock.elapsedRealtime();
                if(both){
                    javax.crypto.SecretKey k=known?(javax.crypto.SecretKey)Link.store().getKey(Link.ALIAS,null):
                        new javax.crypto.spec.SecretKeySpec(secret.getBytes(java.nio.charset.StandardCharsets.US_ASCII),"HmacSHA256");
                    Dual.call(ip,nc.phoneIP,k,null,0,false);
                }else Direct.call(ip,null,null);
                long elapsed=SystemClock.elapsedRealtime()-start;
                Link.ui.post(()->{pending=false;showResult("电脑已响应","已收到TapDeck的握手，耗时 "+elapsed+" ms。没有发送密码或执行脚本。请继续配对或刷新。");});
            }catch(Exception e){
                Link.ui.post(()->{pending=false;showResult("测试未通过",nc.describe(ip,e.getMessage()));});
            }
        });
    }
    void pairForm(){
        note(body,"在手机上启动、切换或停止电脑上的脚本。",6);
        LinearLayout guide=card(17);
        guide.setBackground(bg(0xff1a302f,16));
        add(guide,text("两端直接连接",18,INK,true),0);
        add(guide,text("① 复制下方手机地址，粘贴到电脑「手机直连」。\n② 电脑选「双向直连」并开启，复制连接码。\n③ 回到手机，粘贴连接码后点配对。",14,0xffd6e5ff,false),10);
        LinearLayout c=card(13);
        add(c,text(new NetworkCheck(this).label(),14,MINT,true),0);
        mode=new CheckBox(this);mode.setText("双向直连  ·  IPv6 UDP 48327");mode.setTextColor(INK);
        mode.setChecked(true);add(c,mode,5);
        LinearLayout mobile=add(c,box(false),0);
        mobilePanel(mobile);
        TextView fallback=note(c,"普通 TCP 模式适合同一 Wi-Fi 或已有入站规则的电脑。",4);
        fallback.setVisibility(View.GONE);
        mode.setOnCheckedChangeListener((v,b)->{mobile.setVisibility(b?View.VISIBLE:View.GONE);fallback.setVisibility(b?View.GONE:View.VISIBLE);});
        add(c,text("电脑地址 / 完整连接码",15,INK,true),16);
        address=input(c,"IPv6、IPv4 或粘贴完整连接码");
        address.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS|InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD);
        address.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        address.setTextSize(14);
        address.addTextChangedListener(new android.text.TextWatcher(){
            public void beforeTextChanged(CharSequence s,int a,int b,int c){}
            public void onTextChanged(CharSequence s,int a,int b,int c){}
            public void afterTextChanged(android.text.Editable s){
                String raw=s.toString().trim();
                if((raw.startsWith("KMG5|")||raw.startsWith("KMG52|"))&&pass!=null){
                    String[] parts=raw.split("[|]",-1);
                    if(parts.length==3&&parts[2].trim().length()==24&&parts[1].matches("[A-Fa-f0-9.:]+")){
                        mode.setChecked(parts[0].equals("KMG52"));pass.setText(parts[2].trim());address.setText(parts[1]);address.setSelection(address.length());
                    }
                }
            }
        });
        CheckBox reveal=new CheckBox(this);reveal.setText("显示配对码");reveal.setTextColor(MUTE);
        add(c,text("配对码",15,INK,true),14);
        pass=input(c,"输入电脑上显示的 24 位配对码");
        pass.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        pass.setTransformationMethod(android.text.method.PasswordTransformationMethod.getInstance());pass.setTextSize(14);pass.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        reveal.setOnCheckedChangeListener((v,on)->{
            android.text.method.TransformationMethod m=on?null:android.text.method.PasswordTransformationMethod.getInstance();
            pass.setTransformationMethod(m);
            address.setSelection(address.length());pass.setSelection(pass.length());
        });
        add(c,reveal,6);
        add(c,btn("测试直连",ICE,MINT,()->probe(address.getText().toString())),8);
        TextView pairButton=btn("配对并读取脚本",MINT,PANEL,()->pair());add(c,pairButton,18);
        note(c,"完整连接码会自动选择连接方式。首次配对请在倒计时内完成，勿分享连接码。",12);
        note(body,"保持两端网络稳定。双向模式不需要光猫密码，换网后请重新核对手机地址。",16);
    }
    void pair(){
        if(pending)return;

        String key=pass.getText().toString().toUpperCase(Locale.ROOT).replaceAll("[\\s-]","");

        String ip=address.getText().toString().trim();
        if(ip.startsWith("KMG5|")||ip.startsWith("KMG52|")){
            String[] fields=ip.split("[|]",-1);
            if(fields.length!=3){toast("完整连接码格式不正确");return;}
            mode.setChecked(fields[0].equals("KMG52"));ip=fields[1];key=fields[2].trim().toUpperCase(Locale.ROOT);
        }
        if(ip.isEmpty()){toast("请先填写电脑地址");return;}
        if(!key.matches("[A-Z2-7]{24}")){toast("配对码应为 24 位字母或数字 2 至 7");return;}
        pending=true;toast("正在连接电脑…");
        Link.send(this,"pair",null,useDual()?"dual|"+ip:ip,key,null,(err,r)->{
            pending=false;
            if(isDestroyed())return;
            if(err!=null){showResult("未能配对",err);return;}
            if(pass!=null)pass.setText("");if(address!=null)address.setText("");online=true;error="";page=chooseWidget>0?1:0;scroller.scrollTo(0,0);render();toast("配对成功");
        });
    }
    void sync(String op,String id){
        if(!paired())return;
        if(pending&&!op.equals("stop")){if(op.equals("run"))toast("请等待上次操作完成");return;}
        pending=true;
        Link.call(this,op,id,(err,r)->{
            pending=false;
            if(isFinishing()||isDestroyed())return;
            error=err==null?"":err;online=err==null;
            if(!op.equals("list")){
                if(err!=null)toast(err);
                else{toast(op.equals("stop")?"已发送停止请求":"电脑已接收运行请求");}
            }
            render();
        });
    }
    void home(){
        LinearLayout c=card(16);c.setBackground(bg(0xff1a302f,16));
        LinearLayout line=add(c,box(true),0);
        TextView pc=text(p.getString("computer","我的电脑"),20,INK,true);
        pc.setMaxLines(1);pc.setEllipsize(TextUtils.TruncateAt.END);grow(line,pc,-2,0);
        TextView tag=text(online?"●  已同步":error.isEmpty()?"正在连接":"未连接",12,online?0xff94eacd:0xffffd59e,true);
        line.addView(tag);
        add(c,text(online?p.getString("status","空闲"):error.isEmpty()?"正在刷新…":error,14,0xffd1ddf4,false),9);
        add(c,btn("■    停止运行",0xff39272e,RED,()->sync("stop",null)),15);
        JSONArray a=Link.items(this);
        heading("全部脚本  ·  "+a.length());
        if(a.length()==0)note(body,"在电脑添加录制脚本或外部任务，再点右上角刷新。",10);
        for(int i=0;i<a.length();i++){
            JSONObject item=a.optJSONObject(i);
            final String id=item.optString("id"),key=item.optString("key"),kind=item.optString("kind","");
            boolean external=!kind.isEmpty();
            boolean empty=item.optBoolean("empty");
            LinearLayout row=add(body,box(true),10);row.setBackground(bg(PANEL,14));pad(row,13,14);
            LinearLayout info=box(false);grow(row,info,-2,0);
            TextView title=add(info,text(item.optString("name")+"   ›",17,INK,true),0);
            View.OnClickListener edit=v->{
                if(external){
                    new AlertDialog.Builder(this).setTitle(item.optString("name"))
                      .setMessage(kind+"   /   电脑已授权的外部任务\n\n可绑定到桌面数字键。更改或撤销授权，请在电脑「脚本管理 → 外部任务」操作。")
                      .setPositiveButton("选择数字键",(dialog,which)->go(1)).setNegativeButton("关闭",null).show();
                }else startActivity(new Intent(this,Editor.class).putExtra("id",id).putExtra("name",item.optString("name")));
            };
            row.setOnClickListener(edit);title.setOnClickListener(edit);
            title.setMaxLines(2);title.setEllipsize(TextUtils.TruncateAt.MIDDLE);
            String numbers="";
            for(int n=1;n<=99;n++)if(id.equals(p.getString("n"+n,"")))numbers+=(numbers.isEmpty()?"":", ")+n;
            TextView meta=add(info,text((external?kind:key.isEmpty()?"未设热键":key)+"    ·    "+(numbers.isEmpty()?(external?"电脑已授权":"查看 / 编辑"):"数字键 "+numbers),13,MINT,false),7);
            meta.setOnClickListener(edit);meta.setMinHeight(dp(25));
            TextView b=btn(empty?"空白":"▶  运行",empty?FAINT:MINT,empty?MUTE:PANEL,()->sync("run",id));
            b.setEnabled(!empty);row.addView(b);
        }
        note(body,"点名称编辑录制脚本或查看外部任务。电脑须解锁，点刷新查看执行状态。",15);
    }
    void widgets(){
        if(!paired()){note(body,"配对电脑后即可给数字指定脚本。",10);add(body,btn("去配对",MINT,PANEL,()->go(0)),16);return;}
        if(chooseWidget>0){
            LinearLayout c=card(14);add(c,text("给刚添加的小组件选择数字",16,MINT,true),0);
            note(c,"选择已绑定的数字即可关联。未绑定的数字可先选择脚本。",8);
            add(c,btn("取消关联操作",BG,MUTE,()->{chooseWidget=-1;render();}),8);
        }else note(body,"轻点已绑定的数字即可运行。长按更换绑定或添加到桌面。可绑定已授权的 PY、BAT、CMD 和录制脚本。",8);
        add(body,btn("刷新电脑任务",ICE,MINT,()->sync("list",null)),12);
        if(!error.isEmpty())note(body,error,8);
        for(int r=0;r<3;r++){
            LinearLayout row=add(body,box(true),12);
            for(int u=0;u<3;u++){
                int n=r*3+u+1;JSONObject a=Link.find(this,p.getString("n"+n,""));
                LinearLayout tile=box(false);tile.setGravity(Gravity.CENTER);tile.setBackground(bg(PANEL,15));pad(tile,5,12);
                ImageView pic=new ImageView(this);pic.setImageBitmap(Digits.icon(""+n,a!=null));tile.addView(pic,dp(52),dp(52));
                TextView desc=text(a!=null?a.optString("name"):p.contains("n"+n)?"脚本失效":"未绑定",12,a!=null?INK:MUTE,false);
                desc.setSingleLine(true);desc.setEllipsize(TextUtils.TruncateAt.MIDDLE);desc.setGravity(Gravity.CENTER);add(tile,desc,9);
                tile.setOnClickListener(v->{
                    if(chooseWidget>0||a==null)selectNumber(n);
                    else if(!a.optBoolean("empty"))sync("run",a.optString("id"));
                    else toast("请先录制脚本");
                });
                tile.setOnLongClickListener(v->{selectNumber(n);return true;});
                if(a!=null && chooseWidget<=0){
                    TextView more=add(tile,btn("设置",BG,MINT,()->selectNumber(n)),9);
                    more.setTextSize(13);
                }
                grow(row,tile,-2,u==0?0:9);
            }
        }
        add(body,btn("运行或绑定  ·  10–99",PANEL,MINT,()->{
            String[] data=new String[90];
            for(int j=0;j<90;j++){JSONObject x=Link.find(this,p.getString("n"+(j+10),""));data[j]=(j+10)+"     "+(x==null?"未绑定":x.optString("name"));}
            new AlertDialog.Builder(this).setTitle("选择数字").setItems(data,(dlg,i)->{
                int n=i+10;
                JSONObject item=Link.find(this,p.getString("n"+n,""));
                if(item!=null&&chooseWidget<=0&&!item.optBoolean("empty"))sync("run",item.optString("id"));
                else selectNumber(n);
            }).show();
        }),14);

        int[] ids=Digits.ids(this);
        add(body,btn("管理数字  ·  10–99",PANEL,MINT,()->{
            String[] rows=new String[90];
            for(int i=0;i<90;i++){
                JSONObject it=Link.find(this,p.getString("n"+(i+10),""));
                rows[i]=(i+10)+"     "+(it==null?"未绑定":it.optString("name"));
            }
            new AlertDialog.Builder(this).setTitle("管理数字").setItems(rows,(dlg,i)->selectNumber(i+10)).show();
        }),8);
        heading("已放置的小组件");
        for(int wid:ids){
            int n=Digits.number(this,wid);
            JSONObject script=Link.find(this,p.getString("n"+n,""));
            add(body,btn((n==0?"＋":String.valueOf(n))+"   "+(script==null?"待设置":script.optString("name"))+"   ·   更换数字",PANEL,MINT,()->{chooseWidget=wid;go(1);}),9);
        }
        note(body,"也可长按桌面空白处，找到「小组件 / 窗口小工具」→「TapDeck」→「脚本数字键」。放置后点 ＋ 选择数字。",14);
    }
    void selectNumber(int n){
        JSONObject item=Link.find(this,p.getString("n"+n,""));
        if(item==null){bind(n);return;}
        if(chooseWidget>0){place(n);return;}
        new AlertDialog.Builder(this).setTitle("数字 "+n+"  ·  "+item.optString("name"))
          .setItems(new String[]{"立即运行","添加到桌面","更换脚本","解除绑定"},(d,i)->{
            if(i==0)sync("run",item.optString("id"));else if(i==1)place(n);else if(i==2)bind(n);else{p.edit().remove("n"+n).apply();Digits.refresh(this);render();}
          }).show();
    }
    void bind(int n){
        JSONArray a=Link.items(this);
        if(a.length()==0){toast("请在脚本页刷新列表");return;}
        String[] list=new String[a.length()];
        for(int j=0;j<list.length;j++){JSONObject it=a.optJSONObject(j);list[j]=it.optString("name")+"   "+it.optString("kind",it.optString("key"))+(it.optBoolean("empty")?"  (空白)":"");}
        new AlertDialog.Builder(this).setTitle("数字 "+n+" 运行哪个脚本？").setItems(list,(d,i)->{
            JSONObject it=a.optJSONObject(i);
            if(it.optBoolean("empty")){toast("请在电脑上完成录制");return;}
            p.edit().putString("n"+n,it.optString("id")).apply();Digits.refresh(this);render();
            if(chooseWidget>0){place(n);return;}
            new AlertDialog.Builder(this).setTitle("数字 "+n+" 已绑定").setMessage(it.optString("name")+"\n要添加一个 1×1 桌面小组件吗？")
              .setNegativeButton("完成",null).setPositiveButton("添加到桌面",(dialog,j)->place(n)).show();
        }).show();
    }
    void place(int n){
        if(chooseWidget>0){
            Digits.assign(this,chooseWidget,n);chooseWidget=-1;toast("桌面数字键已更新");render();return;
        }
        try{if(Digits.pin(this,n))return;}catch(Exception ignored){}
        toast("请长按桌面空白处，从小组件中添加「脚本数字键」");
    }
    void settings(){
        LinearLayout pc=card(14);
        add(pc,text(paired()?p.getString("computer","我的电脑"):"未配对电脑",18,INK,true),0);
        if(paired()){
            note(pc,(useDual()?"双向直连  ·  UDP 48327\n":"普通直连  ·  TCP 48326\n")+p.getString("direct5",""),7);
            if(useDual()){
                mobilePanel(pc);
                note(pc,"手机地址变化时，请复制到电脑并重新开启双向直连，然后返回脚本页刷新。",7);
            }
            note(pc,new NetworkCheck(this).label(),6);
            add(pc,btn("测试直连",ICE,MINT,()->probe(p.getString("direct5",""))),10);
            add(pc,btn("更新电脑地址",ICE,MINT,()->{
                EditText field=new EditText(this);
                field.setText(p.getString("direct5",""));field.setSingleLine();field.selectAll();
                new AlertDialog.Builder(this).setTitle("新 IPv6 或 IPv4 地址").setView(field)
                   .setNegativeButton("取消",null).setPositiveButton("保存",(dlg,i)->{
                     try{
                       String host=Direct.literal(field.getText().toString());
                       p.edit().putString("direct5",host).remove("lastSync").apply();
                       online=false;go(0);
                     }catch(Exception e){toast("地址格式有误");}
                   }).show();
            }),12);
            add(pc,btn("断开并清除本机配对",0xff3c242c,RED,()->{
                new AlertDialog.Builder(this).setTitle("清除本机配对？")
                  .setMessage("将移除手机上的配对和数字绑定。换手机时，还需在电脑的「手机直连」中解除配对。")
                  .setNegativeButton("取消",null).setPositiveButton("清除",(d,i)->Link.forget(this,()->{online=false;error="";go(0);})).show();
            }),14);
        }else add(pc,btn("连接电脑",MINT,PANEL,()->go(0)),14);
        heading("应用图标");
        note(body,"选择一种桌面图标。部分桌面需要等一会儿才会刷新。",7);
        for(int r=0;r<2;r++){
            LinearLayout row=add(body,box(true),10);
            for(int u=0;u<3;u++){
                int j=3*r+u;
                boolean active=p.getInt("face",0)==j;
                LinearLayout tile=box(false);tile.setGravity(Gravity.CENTER);
                tile.setBackground(bg(active?ICE:PANEL,15));pad(tile,4,12);
                ImageView im=new ImageView(this);im.setImageResource(icons[j]);tile.addView(im,dp(53),dp(53));
                TextView label=text((active?"✓  ":"")+labels[j],14,active?MINT:INK,true);label.setGravity(Gravity.CENTER);add(tile,label,7);
                tile.setOnClickListener(v->changeFace(j));grow(row,tile,-2,u==0?0:9);
            }
        }
        LinearLayout custom=card(15);
        add(custom,text("自定义图片",17,INK,true),0);
        note(custom,"用相册图片生成打开本应用的桌面快捷方式。应用列表仍显示上方选中的图标。",7);
        add(custom,btn("从相册选择图片",ICE,MINT,()->{
            try{startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("image/*"),42);}
            catch(Exception e){toast("没有可用的图片选择器");}
        }),12);
        note(body,"TapDeck 6.0.0   ·   仅控制已配对电脑",20);
    }
    void changeFace(int n){
        PackageManager pm=getPackageManager();
        try{
            pm.setComponentEnabledSetting(new ComponentName(this,getPackageName()+".Face"+n),PackageManager.COMPONENT_ENABLED_STATE_ENABLED,PackageManager.DONT_KILL_APP);
            for(int i=0;i<icons.length;i++)if(i!=n)pm.setComponentEnabledSetting(new ComponentName(this,getPackageName()+".Face"+i),PackageManager.COMPONENT_ENABLED_STATE_DISABLED,PackageManager.DONT_KILL_APP);
            p.edit().putInt("face",n).apply();render();toast("图标已设为"+labels[n]);
        }catch(Exception e){toast("当前桌面无法切换图标");}
    }
    protected void onActivityResult(int req,int res,Intent i){
        super.onActivityResult(req,res,i);
        if(req!=42||res!=RESULT_OK||i==null||i.getData()==null)return;
        Uri uri=i.getData();
        if(!"content".equals(uri.getScheme()))return;
        ShortcutManager sm=getSystemService(ShortcutManager.class);
        if(sm==null||!sm.isRequestPinShortcutSupported()){toast("此桌面不支持固定快捷方式");return;}
        new Thread(()->{
            try{
                BitmapFactory.Options o=new BitmapFactory.Options();o.inJustDecodeBounds=true;
                try(InputStream s=getContentResolver().openInputStream(uri)){BitmapFactory.decodeStream(s,null,o);}
                if(o.outWidth<1||o.outHeight<1)throw new IOException();
                o.inSampleSize=1; while(Math.max(o.outWidth,o.outHeight)/o.inSampleSize>768)o.inSampleSize*=2;
                o.inJustDecodeBounds=false;
                Bitmap b;
                try(InputStream s=getContentResolver().openInputStream(uri)){b=BitmapFactory.decodeStream(s,null,o);}
                if(b==null)throw new IOException();
                int side=Math.min(b.getWidth(),b.getHeight());
                Bitmap tile=Bitmap.createScaledBitmap(Bitmap.createBitmap(b,(b.getWidth()-side)/2,(b.getHeight()-side)/2,side,side),192,192,true);
                runOnUiThread(()->{
                    try{
                        ShortcutInfo info=new ShortcutInfo.Builder(this,"photo-launch")
                            .setShortLabel("TapDeck").setIcon(Icon.createWithBitmap(tile))
                            .setIntent(new Intent(this,MainActivity.class).setAction(Intent.ACTION_VIEW)).build();
                        sm.updateShortcuts(Collections.singletonList(info));
                        if(!sm.requestPinShortcut(info,null))toast("桌面未接受快捷方式");
                    }catch(Exception e){toast("桌面未允许添加快捷方式");}
                });
            }catch(Exception e){runOnUiThread(()->toast("图片读取失败，请换一张图片"));}
        }).start();
    }
}




