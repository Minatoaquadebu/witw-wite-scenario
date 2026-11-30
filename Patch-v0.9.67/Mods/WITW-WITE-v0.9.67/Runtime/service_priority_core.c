/* Keep foreign-owned depot vehicles unavailable to priority-HQ replacement.
   Scope is one original unit selection/receipt; native selection and receipt
   instructions still execute. Existing unidentified vehicles remain common. */
typedef unsigned int U;
typedef unsigned short H;
typedef struct {int available[2],spare[2],damaged[2];} Fleet;
typedef struct {U errors,last_call,last_city,issues[2],returns[2],moves;Fleet fleet[8192];} Service;
typedef struct {int before[2],foreign[2];} Saved;
typedef struct {U active,owner,unit,errors,entries,issued[2],shared[2];Saved city[8192];U manual_entries,manual_issued[2],manual_shared[2];} Mask;
#define I(p) (*(int *)(p))
#define W(p) (*(H *)(p))
__declspec(noinline) int __cdecl priority_op(U base,Service *s,Mask *m,U call,U *r) {
 U c,i,uid,p,idx,unit;int total,owned,after,used,own;
 if(call==0x1902a3){
  if(m->active){m->errors++;return 0;}
  uid=(U)I(r[2]-12);if(uid>=16384)return 0;
  unit=base+0x486fdb0+uid*744;c=(U)I(unit+544);
  if(c>=8192||r[6]!=c*384||W(unit+604)!=2)return 0;
  p=base+0x456a19c+c*384;if(W(p+40)!=2)return 0;
  idx=*(unsigned char *)(unit+742);if(idx!=1&&idx!=2)return 0;idx--;
  if(s->errors||m->errors)return 0;
  total=I(p+304);owned=s->fleet[c].available[0]+s->fleet[c].available[1];
  if(s->fleet[c].available[0]<0||s->fleet[c].available[1]<0||total<owned){m->errors++;return 0;}
  own=s->fleet[c].available[1-idx];
  m->city[c].before[0]=total-own;m->city[c].before[1]=s->fleet[c].available[idx];
  m->city[c].foreign[0]=own;I(p+304)=total-own;
  m->active=2;m->owner=idx;m->unit=uid;m->manual_entries++;return 0;
 }
 if(call==0x19033d){
  if(m->active!=2)return 0;
  idx=m->owner;unit=base+0x486fdb0+m->unit*744;c=(U)I(unit+544);
  if(c>=8192){m->errors++;return 0;}
  p=base+0x456a19c+c*384;after=I(p+304);I(p+304)=after+m->city[c].foreign[0];
  used=m->city[c].before[0]+s->fleet[c].available[idx]-m->city[c].before[1]-after;
  if(after<0||used<0){m->errors++;m->active=0;return 0;}
  own=s->fleet[c].available[idx];if(own>used)own=used;
  s->fleet[c].available[idx]-=own;m->manual_issued[idx]+=own;m->manual_shared[idx]+=used-own;
  m->active=0;return 0;
 }
 if(call==0x197cc2){
  if(m->active){m->errors++;return 0;}
  unit=r[1]-464;
  if(unit<base+0x486fdb0||unit>=base+0x486fdb0+16384*744||(unit-base-0x486fdb0)%744||W(unit+604)!=2)return 0;
  /* Installed scenario's checked recipient/source class: Soviet=1, West=2. */
  idx=*(unsigned char *)(unit+742);if(idx!=1&&idx!=2)return 0;idx--;
  if(s->errors||m->errors)return 0;
  /* Validate all rows before the first temporary subtraction. */
  for(c=0;c<8192;c++){
   p=base+0x456a19c+c*384;
   for(i=0;i<2;i++){
    total=I(p+304+4*i);owned=((int *)&s->fleet[c])[i*2]+((int *)&s->fleet[c])[i*2+1];
    if(owned<0||total<owned){m->errors++;return 0;}
   }
  }
  for(c=0;c<8192;c++){
   p=base+0x456a19c+c*384;
   for(i=0;i<2;i++){
    total=I(p+304+4*i);own=W(p+40)==2?((int *)&s->fleet[c])[i*2+1-idx]:0;
    m->city[c].before[i]=total-own;m->city[c].foreign[i]=own;I(p+304+4*i)=total-own;
   }
  }
  m->active=1;m->owner=idx;m->unit=(unit-base-0x486fdb0)/744;m->entries++;return 0;
 }
 if(call!=0x197d1b||!m->active)return 0;
 idx=m->owner;
 /* Always restore hidden physical counts, even if an unexpected change is found. */
 for(c=0;c<8192;c++){
  p=base+0x456a19c+c*384;
  for(i=0;i<2;i++){
   after=I(p+304+4*i);I(p+304+4*i)=after+m->city[c].foreign[i];
   used=m->city[c].before[i]-after;
   if(after<0||used<0){m->errors++;continue;}
   own=((int *)&s->fleet[c])[i*2+idx];if(own>used)own=used;
   ((int *)&s->fleet[c])[i*2+idx]-=own;m->issued[idx]+=own;m->shared[idx]+=used-own;
  }
 }
 m->active=0;return 0;
}
