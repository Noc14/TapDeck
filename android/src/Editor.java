package app.kmg.link;
import android.app.*;
import android.os.*;
import android.graphics.*;
import android.graphics.drawable.*;
import android.widget.*;
import android.view.*;
import android.text.*;
import org.json.*;
import java.util.*;

public class Editor extends Activity {
    static final int INK=0xffe8eff6, BLUE=0xff65e1c2, GRAY=0xffa5b6c7, BG=0xff101419, PANEL=0xff19212a;
    static final String[] codes={"key down","key up","mouse move","mouse left down","mouse left up","mouse right down","mouse right up","mouse middle down","mouse middle up","mouse wheel up","mouse wheel down"};
    static final String[] labels={"按键按下","按键松开","鼠标移动","左键按下","左键松开","右键按下","右键松开","中键按下","中键松开","滚轮向上","滚轮向下"};
    String id,rev;
    JSONArray steps;
    boolean dirty,busy;
    TextView save,add,info,raw;
    ListView list;
    ScrollView scroll;
    BaseAdapter adapter;
    int d(int v){return Math.round(getResources().getDisplayMetrics().density*v);}
    LinearLayout box(boolean row){
        LinearLayout l=new LinearLayout(this);l.setOrientation(row?0:1);l.setGravity(Gravity.CENTER_VERTICAL);return l;
    }
    TextView label(String s,int size,int color,boolean bold){
        TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(color);
        if(bold)t.setTypeface(Typeface.DEFAULT_BOLD);
        return t;
    }
    TextView button(String s,Runnable act){
        TextView t=label(s,15,BLUE,true);t.setGravity(Gravity.CENTER);t.setMinHeight(d(46));t.setPadding(d(12),0,d(12),0);
        t.setBackgroundResource(android.R.drawable.list_selector_background);
        t.setOnClickListener(v->act.run());return t;
    }
    void toast(String s){Toast.makeText(this,s,Toast.LENGTH_LONG).show();}
    static String xy(String s){return s.endsWith("%")?String.format(Locale.ROOT,"%.2f%%",Double.parseDouble(s.substring(0,s.length()-1))*100):s;}
    public void onCreate(Bundle state){
        super.onCreate(state);
        id=getIntent().getStringExtra("id");
        LinearLayout root=box(false);root.setBackgroundColor(BG);
        if(Build.VERSION.SDK_INT>=30){
            getWindow().setDecorFitsSystemWindows(false);
            root.setOnApplyWindowInsetsListener((v,in)->{
                Insets b=in.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());
                v.setPadding(b.left,b.top,b.right,b.bottom);return in;
            });
        }
        setContentView(root);
        LinearLayout top=box(true);top.setBackgroundColor(PANEL);
        top.addView(button("‹  返回",this::onBackPressed));
        TextView title=label(getIntent().getStringExtra("name"),18,INK,true);
        title.setSingleLine();title.setEllipsize(TextUtils.TruncateAt.MIDDLE);title.setGravity(Gravity.CENTER);
        top.addView(title,new LinearLayout.LayoutParams(0,-2,1));
        save=button("保存",this::save);top.addView(save);root.addView(top,-1,d(58));
        info=label("",14,GRAY,false);info.setPadding(d(17),d(12),d(17),d(12));root.addView(info,-1,-2);
        list=new ListView(this);list.setBackgroundColor(PANEL);list.setDivider(new ColorDrawable(BG));list.setDividerHeight(d(2));
        root.addView(list,new LinearLayout.LayoutParams(-1,0,1));
        scroll=new ScrollView(this);scroll.setVisibility(View.GONE);
        raw=label("",14,INK,false);raw.setTypeface(Typeface.MONOSPACE);raw.setTextIsSelectable(true);raw.setPadding(d(14),d(12),d(14),d(12));
        scroll.addView(raw);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        LinearLayout bar=box(true);bar.setBackgroundColor(PANEL);
        bar.addView(button("重新读取",()->discard(this::load)),new LinearLayout.LayoutParams(0,-1,1));
        add=button("＋ 添加动作",()->edit(steps.length()));bar.addView(add,new LinearLayout.LayoutParams(0,-1,1));root.addView(bar,-1,d(56));
        adapter=new BaseAdapter(){
            public int getCount(){return steps==null?0:steps.length();}
            public JSONObject getItem(int i){return steps.optJSONObject(i);}
            public long getItemId(int i){return i;}
            public View getView(int i,View old,ViewGroup parent){
                LinearLayout l=box(true);l.setPadding(d(15),d(14),d(12),d(14));
                JSONObject x=getItem(i);JSONArray a=x.optJSONArray("action");
                int k=Arrays.asList(codes).indexOf(x.optString("action_type"));
                TextView n=label(String.format(Locale.ROOT,"%02d",i+1),13,BLUE,true);l.addView(n,d(40),-2);
                LinearLayout mid=box(false);
                mid.addView(label(labels[k],16,INK,true));
                String param=k<2?a.optString(1)+"  ·  VK "+a.optInt(0):a.optString(0).equals("-1")&&a.optString(1).equals("-1")?"当前位置":"X "+xy(a.optString(0))+"   Y "+xy(a.optString(1));
                mid.addView(label(param,13,GRAY,false));l.addView(mid,new LinearLayout.LayoutParams(0,-2,1));
                l.addView(label(x.optInt("delay")+" ms   ›",14,GRAY,false));return l;
            }
        };
        list.setAdapter(adapter);list.setOnItemClickListener((p,v,i,n)->edit(i));
        if(getLastNonConfigurationInstance() instanceof Object[]){
            Object[] cached=(Object[])getLastNonConfigurationInstance();
            steps=(JSONArray)cached[0];rev=(String)cached[1];dirty=(boolean)cached[2];update();
        }else load();
    }
    public Object onRetainNonConfigurationInstance(){return steps==null?null:new Object[]{steps,rev,dirty};}
    void update(){
        boolean ok=steps!=null&&!busy;
        add.setEnabled(ok);add.setAlpha(ok?1:.4f);save.setEnabled(ok&&dirty);save.setAlpha(save.isEnabled()?1:.4f);
        list.setEnabled(ok);adapter.notifyDataSetChanged();
        if(ok){
            long ms=0;for(int i=0;i<steps.length();i++)ms+=steps.optJSONObject(i).optLong("delay");
            info.setText(steps.length()+" 步  ·  等待 "+ms+" ms  ·  "+(dirty?"未保存":"点动作可编辑"));
        }
    }
    void load(){if(busy)return;busy=true;info.setText("正在从电脑读取…");update();Link.call(this,"read",id,this::done);}
    void save(){
        if(busy||steps==null||!dirty)return;
        try{
            JSONObject doc=new JSONObject().put("revision",rev).put("steps",steps);
            busy=true;info.setText("正在保存到电脑…");update();
            Link.send(this,"save",id,null,null,doc,(e,r)->{
                if(e==null){Link.prefs(this).edit().remove("lastSync").apply();toast("已保存到电脑");}
                done(e,r);
            });
        }catch(Exception e){busy=false;update();toast("无法生成脚本");}
    }
    void done(String err,JSONObject r){
        if(isFinishing()||isDestroyed())return;
        busy=false;
        if(err!=null){update();info.setText(err+(dirty?"  ·  修改仍保留":""));return;}
        steps=r.optJSONArray("steps");rev=r.optString("revision");dirty=false;
        boolean advanced=steps==null;
        list.setVisibility(advanced?View.GONE:View.VISIBLE);scroll.setVisibility(advanced?View.VISIBLE:View.GONE);
        if(advanced){info.setText("高级脚本 · 仅供查看，请在电脑源码页编辑");raw.setText(r.optString("text"));}
        update();
    }
    void discard(Runnable action){
        if(busy){toast("请等待电脑回复");return;}
        if(!dirty){action.run();return;}
        new AlertDialog.Builder(this).setMessage("放弃尚未保存到电脑的修改？").setNegativeButton("继续编辑",null).setPositiveButton("放弃",(q,n)->action.run()).show();
    }
    public void onBackPressed(){discard(this::finish);}
    EditText input(LinearLayout parent,String name,String value,boolean num){
        parent.addView(label(name,13,GRAY,true));
        EditText t=new EditText(this);t.setSingleLine();if(num)t.setInputType(InputType.TYPE_CLASS_NUMBER);
        t.setText(value);t.setSelectAllOnFocus(true);parent.addView(t,-1,-2);return t;
    }
    static String keyName(int n){
        if(n>=48&&n<=57||n>=65&&n<=90)return ""+(char)n;
        if(n>=112&&n<=135)return "F"+(n-111);
        switch(n){case 8:return "Back";case 9:return "Tab";case 13:return "Return";case 16:return "Shift";case 17:return "Control";case 18:return "Menu";case 27:return "Escape";case 32:return "Space";case 37:return "Left";case 38:return "Up";case 39:return "Right";case 40:return "Down";case 33:return "Page Up";case 34:return "Page Down";case 35:return "End";case 36:return "Home";case 45:return "Insert";case 46:return "Delete";case 91:return "Win";case 160:return "LShift";case 161:return "RShift";case 162:return "LCtrl";case 163:return "RCtrl";case 164:return "LAlt";case 165:return "RAlt";default:return "VK "+n;}
    }
    void choose(EditText vk,CheckBox ext){
        ArrayList<Integer> values=new ArrayList<>();
        for(int n:new int[]{13,32,9,8,27,46,162,163,160,161,164,165,91,37,38,39,40,36,35,33,34,45})values.add(n);
        for(int i=112;i<=135;i++)values.add(i);
        for(int i=65;i<=90;i++)values.add(i);
        for(int i=48;i<=57;i++)values.add(i);
        String[] items=new String[values.size()];
        for(int i=0;i<items.length;i++){int n=values.get(i);items[i]=keyName(n)+"      ·      "+n;}
        new AlertDialog.Builder(this).setTitle("选择按键").setItems(items,(dlg,pos)->{
            int n=values.get(pos);
            vk.setText(String.valueOf(n));
            ext.setChecked((n>=33&&n<=40)||n==45||n==46||n==91||n==163||n==165);
        }).show();
    }
    Object axis(EditText t){
        String s=t.getText().toString().trim();
        if(s.matches("[01]\\.\\d{1,16}%")&&Double.parseDouble(s.substring(0,s.length()-1))<=1)return s;
        int v=Integer.parseInt(s);if(v< -65535||v>65535)throw new NumberFormatException();return v;
    }
    void change(int i){dirty=true;update();if(i>=0)list.setSelection(i);}
    void move(int i,int j){
        try{Object a=steps.get(i);steps.put(i,steps.get(j));steps.put(j,a);change(j);}catch(Exception e){toast("无法移动");}
    }
    void edit(int i){
        if(busy)return;
        if(i==steps.length()&&i>=10000){toast("最多支持 10000 步");return;}
        JSONObject x=steps.optJSONObject(i);boolean fresh=x==null;
        JSONArray a=fresh?null:x.optJSONArray("action");
        int kind=fresh?0:Arrays.asList(codes).indexOf(x.optString("action_type"));
        LinearLayout f=box(false);f.setPadding(d(22),d(10),d(22),d(6));
        ScrollView sv=new ScrollView(this);sv.addView(f);
        Spinner sp=new Spinner(this);
        sp.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,labels));sp.setSelection(kind);
        f.addView(sp,-1,d(48));
        EditText delay=input(f,"动作前等待（毫秒）",fresh?"0":x.optString("delay"),true);
        LinearLayout kb=box(false),mouse=box(false);f.addView(kb,-1,-2);f.addView(mouse,-1,-2);
        EditText vk=input(kb,"Windows 键码（1–254）",kind<2&&!fresh?a.optString(0):"65",true);
        TextView hint=label("",14,BLUE,false);LinearLayout keyrow=box(true);keyrow.addView(hint,new LinearLayout.LayoutParams(0,-2,1));kb.addView(keyrow,-1,-2);
        Runnable name=()->{try{int n=Integer.parseInt(vk.getText().toString());hint.setText(!fresh&&kind<2&&a.optInt(0)==n?a.optString(1):keyName(n));}catch(Exception e){hint.setText("");}};
        vk.addTextChangedListener(new TextWatcher(){public void beforeTextChanged(CharSequence s,int i,int b,int c){}public void onTextChanged(CharSequence s,int i,int b,int c){name.run();}public void afterTextChanged(Editable e){}});
        name.run();
        CheckBox ext=new CheckBox(this);ext.setText("扩展键");ext.setChecked(!fresh&&kind<2&&a.optInt(2)==1);kb.addView(ext);keyrow.addView(button("选择常用键  ›",()->choose(vk,ext)));
        EditText xx=input(mouse,"X",kind>=2?a.optString(0):"-1",false),yy=input(mouse,"Y",kind>=2?a.optString(1):"-1",false);
        mouse.addView(label("两项均填整数像素或原始比例。0.5% 表示一半，两个 -1 表示当前位置。",13,GRAY,false));
        kb.setVisibility(kind<2?0:8);mouse.setVisibility(kind<2?8:0);
        sp.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){
            public void onNothingSelected(AdapterView<?> p){}
            public void onItemSelected(AdapterView<?> p,View v,int pos,long id){kb.setVisibility(pos<2?0:8);mouse.setVisibility(pos<2?8:0);}
        });
        AlertDialog dlg=new AlertDialog.Builder(this).setTitle(fresh?"添加动作":"第 "+(i+1)+" 步").setView(sv).setPositiveButton("应用",null).setNegativeButton("取消",null).create();
        if(!fresh){
            LinearLayout buttons=box(true);f.addView(buttons);
            if(i>0)buttons.addView(button("上移",()->{move(i,i-1);dlg.dismiss();}));
            if(i+1<steps.length())buttons.addView(button("下移",()->{move(i,i+1);dlg.dismiss();}));
            TextView del=button("删除",()->{steps.remove(i);change(Math.min(i,steps.length()-1));dlg.dismiss();});del.setTextColor(0xffff96a1);buttons.addView(del);
        }
        dlg.show();dlg.getButton(-1).setOnClickListener(v->{
            try{
                int k=sp.getSelectedItemPosition(),ms=Integer.parseInt(delay.getText().toString());
                if(ms<0||ms>86400000){toast("等待时间应在 0–86400000 毫秒内");return;}
                JSONArray args=new JSONArray();
                if(k<2){
                    int n=Integer.parseInt(vk.getText().toString());
                    if(n<1||n>254){toast("键码应在 1–254 内");return;}
                    args.put(n).put(hint.getText().toString()).put(ext.isChecked()?1:0);
                }else{
                    Object u=axis(xx),z=axis(yy);if(u.getClass()!=z.getClass()){toast("两个坐标请使用相同格式");return;}
                    args.put(u).put(z);
                }
                steps.put(i,new JSONObject().put("type","event").put("event_type",k<2?"EK":"EM").put("action_type",codes[k]).put("delay",ms).put("action",args));
                dlg.dismiss();change(i);
            }catch(Exception e){toast("请检查等待、键码或坐标格式");}
        });
    }
}
