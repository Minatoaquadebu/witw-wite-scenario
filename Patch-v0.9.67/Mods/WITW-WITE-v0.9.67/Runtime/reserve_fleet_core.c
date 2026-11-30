/* D-only isolated reserve-theater vehicle ownership arithmetic.
   No CRT, external calls, globals, floating point or native-city storage. */
typedef unsigned int U;
typedef unsigned short H;
typedef unsigned char B;
typedef struct { int available[2],used[2]; } Fleet;
typedef struct {
    U active,context,row,excluded_available,excluded_used,return_address;
    U errors,entries,issued[2],returned[2];
    Fleet fleet[64];
    U failures[4],first[12];
    U nested_same_source;
} State;
#define I(p) (*(int *)(p))
#define W(p) (*(H *)(p))
#define BYTE(p) (*(B *)(p))
#define FAIL(n) { s->failures[n]++; if(!s->errors) { s->first[0]=op;s->first[1]=id;s->first[2]=value;s->first[3]=s->active;s->first[4]=context;s->first[5]=box;s->first[6]=I(context+196);s->first[7]=I(context+200);s->first[8]=s->fleet[box].available[0];s->first[9]=s->fleet[box].available[1];s->first[10]=s->fleet[box].used[0];s->first[11]=s->fleet[box].used[1]; } s->errors++; }

__declspec(noinline) int __cdecl reserve_op(U base,State *s,int op,U id,int value) {
    U record,nation,side,box,root,context,owner,index;
    int total,common,quantity[3],award[3],remain,i,best,result,old;
    Fleet *f;
    if (op==0 || op==5) {
        if (op==0) {
            if (id>=16384) return 0;
            record=base+0x486fdb0+744*id;
            side=W(record+604);nation=W(record+606);box=W(record+672);
        } else {
            if (id>=4096) return 0;
            record=base+0x543f4f8+308*id;
            side=W(record+40);nation=W(record+174);box=W(record+264);
        }
        if (side!=2 || box==0 || box>=64) return 0;
        /* WEST is validated against native_trials by the Python loader. */
        if (nation==12) owner=12;
        else if (nation==8 || nation==9 || nation==10 || nation==11 || nation==13 || nation==15 || nation==16 || nation==17 || nation==18 || nation==19 || nation==20 || nation==21 || nation==22 || nation==23 || nation==24 || nation==25 || nation==26 || nation==28 || nation==29 || nation==32 || nation==38) owner=15;
        else return 0;
        root=(U)I(base+0x60d98d8);context=root+box*78700;
        if (context>=(U)I(base+0x60d98dc) || I(context+64)!=2 || !BYTE(context+141)) return 0;
        /* Native reserve resupply calls equipment replacement recursively.
           The outer frame already isolated this exact source fleet. Do not
           isolate it again or overwrite its original return address. */
        if (s->active) {
            if(s->active==owner && s->context==context) {s->nested_same_source++;return 0;}
            FAIL(0);return 0;
        }
        f=&s->fleet[box];index=owner==15;
        if (I(context+196)<f->available[index] || I(context+200)<f->used[index]) { FAIL(1);return 0; }
        s->active=owner;s->context=context;s->row=box;s->entries++;
        s->excluded_available=I(context+196)-f->available[index];
        s->excluded_used=I(context+200)-f->used[index];
        I(context+196)=f->available[index];I(context+200)=f->used[index];
        return 1;
    }
    if (op==1) {
        if (!s->active) { s->errors++;return 0; }
        f=&s->fleet[s->row];index=s->active==15;context=s->context;
        f->available[index]=I(context+196);f->used[index]=I(context+200);
        I(context+196)+=s->excluded_available;I(context+200)+=s->excluded_used;
        s->active=0;return 1;
    }
    if (op==4) {
        if (!s->active) return 0;
        if (!(id==0x18b95a || id==0x18b971 || id==0x18f493 || id==0x18f4a6 || id==0x18f657 || id==0x18f66a || id==0x18f81d || id==0x18f830 || id==0x18fc03 || id==0x18fc1e || id==0x18fd4a || id==0x18fd68 || id==0x18fe93 || id==0x18feb1)) return 0;
        index=s->active==15;
        if (value<0) s->issued[index]-=value;
        return (s->active<<12)+3902;
    }
    root=(U)I(base+0x60d98d8);context=id;
    if (context<root || context>=(U)I(base+0x60d98dc) || (context-root)%78700) return value;
    box=(context-root)/78700;
    if (box>=64 || I(context+64)!=2) return value;
    if (s->active) { FAIL(2);return value; }
    f=&s->fleet[box];
    if (op==2) {
        for (i=0;i<2;i++) { f->available[i]+=f->used[i];f->used[i]=0; }
        return value;
    }
    if (op==3) {
        /* Native code already subtracted its floor(total / 4). Distribute
           exactly that return among owners, including unassigned legacy cars. */
        total=I(context+196)+value;
        common=total-f->available[0]-f->available[1];
        if (common<0 || value<0 || total/4!=value) { FAIL(3);return value; }
        quantity[0]=common;quantity[1]=f->available[0];quantity[2]=f->available[1];
        remain=value;
        for (i=0;i<3;i++) { award[i]=quantity[i]/4;remain-=award[i]; }
        while (remain>0) {
            best=0;
            for (i=1;i<3;i++) if ((quantity[i]%4)>(quantity[best]%4)) best=i;
            award[best]++;quantity[best]-=quantity[best]%4;remain--;
        }
        for (i=0;i<2;i++) {
            result=award[i+1];f->available[i]-=result;s->returned[i]+=result;
            record=base+0x20b1170+4*((i?15:12)*4096+3902);
            I(record)+=result;
        }
        return award[0];
    }
    return value;
}
