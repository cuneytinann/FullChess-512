// ordcap.c: 1 derinlikli bot iki kişilik alfabeye (P1 R2 B3 K4 N5 Q6) geçerse alma testi (03.12.2026, gece).
// Yapı: [and al,m] [op al,i] [cmp al,c] jA NEXT ; [op2 al,j] jB KING (CF = 1, ZF = 0) ; [0-2 ek komut].
// Alınan taşın değeri değer sırasında artmalı: P < N < B < R < Q (1 derinlikte yalnız sıra önemli), < 0x80.
// Sonuç: bu ailede 2 ek komuta kadar çözüm yok. En kısası 18 bayt: iki kişilik alma testi (12) + 3 komut
// (bkz. remap3.c). Net: boot +3, DOS +5 bayt; uygulanmadı. Derleme: gcc -O2 ordcap.c -o ordcap ; ./ordcap 2
// Ordered cap for the two-player alphabet (P1 R2 B3 K4 N5 Q6) in the 1-ply bot.
// Structure: [and m]? [op1 i] [cmp c]? jA NEXT ; [op2 j] jB KING (CF=1,ZF=0) ; [suffix 0..2 ops] -> move
// move values: increasing P<N<B<R<Q, positive (<0x80); report bit6 property.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
static int par(int x){x&=255;int c=0;while(x){c+=x&1;x>>=1;}return (c%2)==0;}
typedef struct {int al,cf,zf,sf,pf,of;} F;
enum{ADD,SUB,XOR,OR,AND,CMP,TEST,ADC,SBB,NOPI};
static F flg(int op,int a,int c,int cfin){ F f; int r;
  switch(op){
   case ADD: r=a+c; f.cf=r>>8; f.of=((a^r)&(c^r)&0x80)!=0; break;
   case SUB: r=a-c; f.cf=r<0; f.of=((a^c)&(a^r)&0x80)!=0; break;
   case XOR: r=a^c; f.cf=0; f.of=0; break;
   case OR: r=a|c; f.cf=0; f.of=0; break;
   case AND: r=a&c; f.cf=0; f.of=0; break;
   case CMP: r=a-c; f.cf=r<0; f.of=((a^c)&(a^r)&0x80)!=0; r&=255; f.al=a; f.zf=r==0; f.sf=r>>7; f.pf=par(r); return f;
   case TEST: r=a&c; f.cf=0; f.of=0; f.al=a; f.zf=r==0; f.sf=r>>7; f.pf=par(r); return f;
   case ADC: r=a+c+cfin; f.cf=r>>8; f.of=((a^r)&(c^r)&0x80)!=0; break;
   case SBB: r=a-c-cfin; f.cf=r<0; f.of=((a^c)&(a^r)&0x80)!=0; break;
  }
  r&=255; f.al=r; f.zf=r==0; f.sf=r>>7; f.pf=par(r); return f; }
static int cond(F*f,int c){ switch(c){case 0:return f->cf;case 1:return f->zf;case 2:return f->sf;case 3:return f->pf;case 4:return f->of;case 5:return f->cf||f->zf;case 6:return f->sf!=f->of;case 7:return f->zf||(f->sf!=f->of);} return 0;}
static const char*cn[]={"jc","jz","js","jp","jo","jbe","jl","jle"};
static const char*on[]={"add","sub","xor","or","and","cmp","test","adc","sbb"};
// unary suffix ops (AL only): 2-byte: add/sub/xor/or/and imm (5*256), neg, not, shl/shr/sar/rol/ror 1 ; 3-byte: shifts/rotates by 2..7
typedef struct {int kind,imm,cost;} U;
static U us[2000]; static int nus=0;
static int uap(int a,U*u){ int k=u->kind,c=u->imm;
  switch(k){ case 0: return (a+c)&255; case 1: return (a^c); case 2: return a|c; case 3: return a&c; case 4: return (-a)&255; case 5: return (~a)&255;
   case 6: return (a<<c)&255; case 7: return a>>c; case 8: return ((int8_t)a>>c)&255; case 9: return ((a<<c)|(a>>(8-c)))&255; case 10: return ((a>>c)|(a<<(8-c)))&255; }
  return a; }
static const char*un[]={"add","xor","or","and","neg","not","shl","shr","sar","rol","ror"};
// value rank by type code: P1->1, R2->4, B3->3, K4->(king), N5->2, Q6->5
static int rank_of[8]={0,1,4,3,0,2,5,0};
static int ordered(int*v,int needbit6){ // v[rank 1..5]
  for(int r=1;r<=5;r++){ if(v[r]<=0||v[r]>=128) return 0; if(r>1&&v[r]<=v[r-1]) return 0; if(needbit6&&!(v[r]&0x40)) return 0; } return 1; }
#define HB 24
static uint64_t *hk;
static int seen(uint64_t h){ size_t m=(1ULL<<HB)-1, i=h&m; while(hk[i]){ if(hk[i]==h) return 1; i=(i+1)&m;} hk[i]=h; return 0; }
static uint64_t hv(int*v,int n,int salt){ uint64_t h=1469598103934665603ULL^(salt*0x9E3779B97F4A7C15ULL); for(int i=0;i<n;i++){h^=v[i]; h*=1099511628211ULL;} return h|1; }
int main(int argc,char**argv){
  int maxsuf=atoi(argv[1]); // suffix ops 0..2
  hk=calloc(1ULL<<HB,8);
  for(int k=0;k<4;k++) for(int c=0;c<256;c++){ us[nus].kind=k; us[nus].imm=c; us[nus].cost=2; nus++; }
  us[nus].kind=4; us[nus].cost=2; nus++; us[nus].kind=5; us[nus].cost=2; nus++;
  for(int k=6;k<=10;k++) for(int c=1;c<=7;c++){ us[nus].kind=k; us[nus].imm=c; us[nus].cost=(c==1)?2:3; nus++; }
  // inputs after xor al,ch (FRONT 0xFF)
  int inval[20],cls[20],typ[20],nin=0;
  int own[]={1,2,0x82,3,4,0x84,5,6,9}; int ownt[]={1,2,2,3,4,4,5,6,1};
  int en[]={0x21,0x29,0x22,0xA2,0x23,0x24,0xA4,0x25,0x26}; int ent[]={1,1,2,2,3,4,4,5,6};
  int eidx[9];
  for(int i=0;i<9;i++){ inval[nin]=own[i]; cls[nin]=0; typ[nin]=ownt[i]; nin++; }
  for(int i=0;i<9;i++){ eidx[i]=nin; inval[nin]=en[i]; cls[nin]=(ent[i]==4)?1:2; typ[nin]=ent[i]; nin++; }
  inval[nin]=0xFF; cls[nin]=0; nin++; inval[nin]=0xDF; cls[nin]=0; nin++;
  long nE=0,nR=0; int best=99;
  for(int m=0;m<256;m++) for(int op=0;op<5;op++) for(int i=0;i<256;i++){
    int al[20]; F f1[20];
    for(int k=0;k<nin;k++){ f1[k]=flg(op,inval[k]&m,i,0); al[k]=f1[k].al; }
    if(seen(hv(al,nin,op*7+1))) continue;
    for(int usecmp=0;usecmp<2;usecmp++) for(int c=0;c<(usecmp?256:1);c++){
      F fl[20]; for(int k=0;k<nin;k++){ fl[k]= usecmp? flg(CMP,al[k],c,0) : f1[k]; }
      for(int ca=0;ca<16;ca++){ int A=ca&7,pa=ca>>3; int good=1;
        for(int k=0;k<nin&&good;k++){ int ta=cond(&fl[k],A)^pa; if((cls[k]==0)!=ta) good=0; }
        if(!good) continue;
        int ev[9], ecf[9]; for(int e=0;e<9;e++){ ev[e]=al[eidx[e]]; ecf[e]=fl[eidx[e]].cf; }
        int basecost=(m!=255?2:0)+2+(usecmp?2:0)+2;
        if(seen(hv(ev,9,1000+basecost))) continue; nE++;
        for(int op2=0;op2<NOPI;op2++) for(int j=0;j<256;j++){
          F g[9]; for(int e=0;e<9;e++) g[e]=flg(op2,ev[e],j,ecf[e]);
          for(int cb=0;cb<16;cb++){ int B=cb&7,pb=cb>>3; int gd=1;
            for(int e=0;e<9&&gd;e++){ int k=eidx[e]; int tb=cond(&g[e],B)^pb; if(cls[k]==1){ if(!tb||!(g[e].cf&&!g[e].zf)) gd=0; } else if(tb) gd=0; }
            if(!gd) continue;
            // remaining values by rank; consistency per type
            int v[6]={0,-1,-1,-1,-1,-1}; int ok=1;
            for(int e=0;e<9&&ok;e++){ int k=eidx[e]; if(cls[k]!=2) continue; int r=rank_of[typ[k]]; int a=g[e].al; if(v[r]<0) v[r]=a; else if(v[r]!=a) ok=0; }
            if(!ok) break; // inconsistent: other cb won't help (values same)
            int cost=basecost+2+2;
            if(seen(hv(v+1,5,77))) break; nR++;
            // suffix 0
            for(int need=1;need>=0;need--){
              if(ordered(v,need)){ printf("[%d%s] and 0x%x; %s 0x%x; %s0x%x; %s%s NEXT; %s 0x%x; %s%s KING; -> %d %d %d %d %d\n",cost,need?" b6":"",m,on[op],i,usecmp?"cmp ":"(nocmp) ",c,pa?"n":"",cn[A],on[op2],j,pb?"n":"",cn[B],v[1],v[2],v[3],v[4],v[5]); fflush(stdout); }
            }
            if(maxsuf>=1) for(int u=0;u<nus;u++){ int w[6]; for(int r=1;r<=5;r++) w[r]=uap(v[r],&us[u]);
              for(int need=1;need>=0;need--) if(ordered(w,need)){ printf("[%d%s] and 0x%x; %s 0x%x; %s0x%x; %s%s NEXT; %s 0x%x; %s%s KING; %s %d -> %d %d %d %d %d\n",cost+us[u].cost,need?" b6":"",m,on[op],i,usecmp?"cmp ":"(nocmp) ",c,pa?"n":"",cn[A],on[op2],j,pb?"n":"",cn[B],un[us[u].kind],us[u].imm,w[1],w[2],w[3],w[4],w[5]); fflush(stdout); break; }
              if(maxsuf>=2) for(int u2=0;u2<nus;u2++){ int x[6]; for(int r=1;r<=5;r++) x[r]=uap(w[r],&us[u2]);
                if(ordered(x,0)){ int nb=ordered(x,1); printf("[%d%s] and 0x%x; %s 0x%x; %s0x%x; %s%s NEXT; %s 0x%x; %s%s KING; %s %d; %s %d -> %d %d %d %d %d\n",cost+us[u].cost+us[u2].cost,nb?" b6":"",m,on[op],i,usecmp?"cmp ":"(nocmp) ",c,pa?"n":"",cn[A],on[op2],j,pb?"n":"",cn[B],un[us[u].kind],us[u].imm,un[us[u2].kind],us[u2].imm,x[1],x[2],x[3],x[4],x[5]); fflush(stdout); }
              } }
            break;
          }
        }
      }
    }
  }
  fprintf(stderr,"E %ld R %ld\n",nE,nR);
}
