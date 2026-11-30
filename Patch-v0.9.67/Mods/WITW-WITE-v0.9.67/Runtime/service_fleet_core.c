/* Physical-depot source accounts. Existing unassigned fleets remain common.
   Identified purchases and returns retain their source through use and repair. */
typedef unsigned int U;
typedef unsigned short H;
typedef unsigned long long Q;
typedef struct { int available[2],spare[2],damaged[2]; } Fleet;
typedef struct { U errors,last_call,last_city,issues[2],returns[2],moves;Fleet fleet[8192];U diagnostic[16],trace_count,trace[64][16],transfer_entries,transferred[2],combat_entries,combat_losses[2],evacuation_entries,evacuated[2],evacuation_probe[2][4]; } State;
#define I(p) (*(int *)(p))
#define W(p) (*(H *)(p))
__forceinline void trace(State *s,U call,U cid,U cp,int qty,U *r) {
 U *t,i;if(cid!=2983)return;t=s->trace[(s->trace_count++)&63];
 t[0]=call;t[1]=cid;t[2]=(U)qty;t[3]=I(cp+304);t[4]=I(cp+308);
 for(i=0;i<6;i++)t[5+i]=((U *)&s->fleet[cid])[i];
 t[11]=r[5];t[12]=r[6];t[13]=r[4];t[14]=r[7];t[15]=r[2];
}
__forceinline U owner(U nation) {
 if(nation==12)return 12;
 if(nation==8||nation==9||nation==10||nation==11||nation==13||nation==15||nation==16||nation==17||nation==18||nation==19||nation==20||nation==21||nation==22||nation==23||nation==24||nation==25||nation==26||nation==28||nation==29||nation==32||nation==38)return 15;
 return 0;
}
__forceinline U muldiv(U a,U b,U d,U *remainder) {
 Q product=(Q)a*b;U q=0,r=0,i;
 for(i=0;i<64;i++){r=(r<<1)+(U)(product>>63);product<<=1;q<<=1;if(r>=d){r-=d;q++;}}
 *remainder=r;return q;
}
__forceinline void split(int total,int sov,int west,int amount,int *out) {
 U remainders[3],i,left,best;int counts[3];counts[0]=total-sov-west;counts[1]=sov;counts[2]=west;
 if(!total){out[0]=out[1]=out[2]=0;return;}
 left=amount;
 for(i=0;i<3;i++){out[i]=muldiv(counts[i],amount,total,&remainders[i]);left-=out[i];}
 while(left){best=0;for(i=1;i<3;i++)if(remainders[i]>remainders[best])best=i;out[best]++;remainders[best]=0;left--;}
}
__declspec(noinline) int __cdecl service_op(U base,State *s,U call,U *r) {
 U uid,cp,cid,unit,nation,which=0,index,i;int qty=(int)r[5],total=0,awards[3];Fleet *f;
 if(s->errors)return 0;
 if(call==0x3d67c4){
  if(r[1]!=0xc000||r[4]>=16384)return 0;
  unit=base+0x486fdb0+r[4]*744;if(W(unit+604)!=2)return 0;
  nation=owner(W(unit+606));if(!nation)return 0;
  return (nation<<12)+3902;
 }
 if(call==0x1902b6||call==0x1902e3||call==0x1902f7){
  if(r[1]!=0xc000)return 0;
  uid=(U)I(r[2]-12);if(uid>=16384)return 0;
  unit=base+0x486fdb0+uid*744;cid=(U)I(unit+544);
  if(cid>=8192||W(unit+604)!=2)return 0;
  cp=base+0x456a19c+cid*384;if(W(cp+40)!=2)return 0;
  nation=owner(W(unit+606));if(!nation)return 0;index=nation==15;
  if(qty<0){s->fleet[cid].available[index]-=qty;s->issues[index]-=qty;}
  return (nation<<12)+3902;
 }
 if(call==0x195b38||call==0x195b42||call==0x195b50||call==0x195b89){
  U from=r[4],to=call==0x195b89?r[7]:r[6];int moved,retained,*src,*dst;
  if(from>=8192*384||to>=8192*384||from%384||to%384||from==to)return 0;
  cp=base+0x456a19c+from;cid=from/384;f=&s->fleet[cid];
  if(W(cp+40)!=2)return 0;
  s->transfer_entries++;
  which=(call==0x195b42||call==0x195b50)?5:4;
  total=I(cp+(which==5?308:304));
  src=which==5?f->spare:f->available;dst=s->fleet[to/384].spare;
  if(!src[0]&&!src[1])return 0;
  qty=call==0x195b89?(int)r[5]:call==0x195b42?total:(int)r[1];
  moved=(int)r[1];if(call==0x195b89)moved=qty;
  trace(s,call,cid,cp,qty,r);
  if(W(base+0x456a19c+to+40)!=2||src[0]<0||src[1]<0||total<0||qty<0||qty>total||moved<0||(U)src[0]+(U)src[1]>(U)total)goto invalid;
  split(total,src[0],src[1],qty,awards);
  retained=awards[1]+awards[2];
  /* The native shortfall branch clears the whole source spare field but can
     deliver a different count. Refuse to silently erase identified vehicles. */
  if(retained>moved)goto invalid;
  for(i=0;i<2;i++){src[i]-=awards[i+1];dst[i]+=awards[i+1];s->transferred[i]+=awards[i+1];}
  s->moves++;return 0;
 }
 if(call==0x186224||call==0x1863ad||call==0x1863c4||call==0x1863d7||call==0x18649d||call==0x1864b4||call==0x1864c7||call==0x1865b0||call==0x1865c7||call==0x1865da){
  if(r[1]!=0xc000)return 0; /* native helper's saved current ESI */
  uid=(U)I(r[2]-20);cid=r[0];
  if(uid>=16384||cid>=8192)return 0;
  unit=base+0x486fdb0+uid*744;cp=base+0x456a19c+cid*384;
  if(W(unit+604)!=2||W(cp+40)!=2)return 0;
  nation=owner(W(unit+606));if(!nation)return 0;index=nation==15;
  trace(s,call,cid,cp,qty,r);
  if(qty<0){s->fleet[cid].available[index]-=qty;s->issues[index]-=qty;}
  return (nation<<12)+3902;
 }
 if(call==0x197789){
  unit=r[1]-604;cp=base+0x456a19c+r[6];cid=r[6]/384;
  if(unit<base+0x486fdb0||unit>=base+0x486fdb0+16384*744||(unit-base-0x486fdb0)%744||cid>=8192||r[6]%384||W(unit+604)!=2||W(cp+40)!=2)return 0;
  nation=W(unit+738);if(nation!=18&&nation!=21)return 0;
  trace(s,call,cid,cp,qty,r);
  if(qty<0)goto invalid;
  s->fleet[cid].available[nation==21]+=qty;return 0;
 }
 if(call==0x186805){cp=base+0x456a19c+r[7];qty=(int)r[4];which=1;}
 else if(call==0x187fee){cp=base+0x456a19c+r[6];qty=(int)r[4];which=1;}
 else if(call==0x189828){cp=r[0]-168;qty=(int)r[6];which=2;}
 else if(call==0x1986d8||call==0x2bec1b){cp=r[9]-52;which=3;}
 else if(call==0x195e75){cp=r[9]-40;which=3;}
 else if(call==0x19608b){cp=r[9]-316;which=3;}
 else if(call==0x195fc9){cp=base+0x456a19c+r[0];which=3;}
 else if(call==0x191182){cp=base+0x456a19c+r[4];qty=(int)r[0];which=4;}
 else if(call==0x328de9||call==0x328df4){
  U offset=(U)I(r[3]+4+0x18);
  U *probe=s->evacuation_probe[call==0x328df4];
  probe[0]++;probe[1]=r[6];probe[2]=offset;
  if(offset>=8192*384||offset%384)return 0;
  cp=base+0x456a19c+offset;probe[3]=W(cp+40);
  if(r[6]!=2)return 0; /* The native argument is the ownership context of the returned vehicles. */
  which=call==0x328de9?5:6;
 }
 else return 0;
 if(which==3&&(r[1]!=0xc000||r[6]!=12*4096+1483))return 0;
 if(cp<base+0x456a19c||cp>=base+0x456a19c+8192*384||(cp-base-0x456a19c)%384||(which<5&&W(cp+40)!=2))return 0;
 cid=(cp-base-0x456a19c)/384;f=&s->fleet[cid];
 trace(s,call,cid,cp,qty,r);
 total=I(cp+((which==2||which==6)?308:304));
 if(which==5)total+=I(r[3]+4+0x20);
 if(which==6)total+=(int)r[1];
 if(call==0x1986d8||call==0x195e75)total+=qty; /* native subtraction precedes helper */
 if(qty<0||total<qty||total<0)goto invalid;
 if(which>=5){
  int *lane=which==5?f->available:f->spare;
  if(lane[0]<0||lane[1]<0||(U)lane[0]+(U)lane[1]>(U)total||I(cp+(which==5?304:308))!=qty)goto invalid;
  split(total,lane[0],lane[1],qty,awards);
  for(i=0;i<2;i++){
   I(base+0x20b1170+4*((i?15:12)*4096+3902))+=awards[i+1];
   s->returns[i]+=awards[i+1];s->evacuated[i]+=awards[i+1];
   s->combat_losses[i]+=lane[i]-awards[i+1];lane[i]=0;
  }
  I(base+0x20b1170+4*(12*4096+1483))-=awards[1]+awards[2];
  s->evacuation_entries++;
 }else if(which==2){
  if(f->spare[0]<0||f->spare[1]<0||(U)f->spare[0]+(U)f->spare[1]>(U)total)goto invalid;
  split(total,f->spare[0],f->spare[1],qty,awards);
  for(i=0;i<2;i++){f->damaged[i]+=awards[i+1];f->available[i]+=f->spare[i]-awards[i+1];f->spare[i]=0;}
 }else{
  if(f->available[0]<0||f->available[1]<0||(U)f->available[0]+(U)f->available[1]>(U)total)goto invalid;
  split(total,f->available[0],f->available[1],qty,awards);
  for(i=0;i<2;i++){
   f->available[i]-=awards[i+1];
   if(which==1)f->spare[i]+=awards[i+1];
   else if(which==3){I(base+0x20b1170+4*((i?15:12)*4096+3902))+=awards[i+1];s->returns[i]+=awards[i+1];}
   else s->combat_losses[i]+=awards[i+1];
  }
  /* The native caller reuses EDX for freight conversion after its helper.
     Keep that original total intact. Remove the owned portion immediately
     before the helper loads/adds the full total to the common account. */
  if(which==3)I(base+0x20b1170+4*(12*4096+1483))-=awards[1]+awards[2];
  if(which==4&&qty)s->combat_entries++;
 }
 s->moves++;return 0;
 invalid:s->errors++;s->last_call=call;s->last_city=cid;
 s->diagnostic[0]=qty;s->diagnostic[1]=total;s->diagnostic[2]=which;
 for(i=0;i<6;i++)s->diagnostic[3+i]=((U *)&s->fleet[cid])[i];
 s->diagnostic[9]=I(cp+304);s->diagnostic[10]=I(cp+308);
 for(i=0;i<5;i++)s->diagnostic[11+i]=r[4+i];
 return 0;
}
