// cap2p.c: iki kişilik sürümün alma testi (taş kodları P1 R2 B3 K4 N5 Q6), aynı yapı (bkz. cap1.c).
// Alınan taşın değerinde 6. bit 1 olmalı (taş baytlarında 6. bit hiç yok): cont testi or/and/cmp.
// Sonuç: 12 bayt, örn. and al,0x2b; add al,0x55; cmp al,0x60; jle NEXT; cmp al,0x76; jc KING
// Derleme: gcc -O2 cap2p.c -o cap2p
// cpu1 cap, 12-byte structures: [and m][op1 i][cmp c] jA NEXT; [op2 j] jB KING; move  (also no-and / no-cmp variants)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
static int inval[20], cls[20], typ[20], nin;
static int par(int x){x&=255;int c=0;while(x){c+=x&1;x>>=1;}return (c%2)==0;}
typedef struct {int al,cf,zf,sf,pf,of;} F;
static F flg(int op,int a,int c){ F f; int r;
  switch(op){
   case 0: r=a+c; f.cf=r>>8; f.of=((a^r)&(c^r)&0x80)!=0; break; // add
   case 1: r=a-c; f.cf=r<0; f.of=((a^c)&(a^r)&0x80)!=0; break; // sub
   case 2: r=a^c; f.cf=0; f.of=0; break; // xor
   case 3: r=a|c; f.cf=0; f.of=0; break; // or
   case 4: r=a&c; f.cf=0; f.of=0; break; // and
   case 5: r=a-c; f.cf=r<0; f.of=((a^c)&(a^r)&0x80)!=0; r&=255; f.al=a; f.zf=r==0; f.sf=r>>7; f.pf=par(r); return f; // cmp
   case 6: r=a&c; f.cf=0; f.of=0; r&=255; f.al=a; f.zf=r==0; f.sf=r>>7; f.pf=par(r); return f; // test
  }
  r&=255; f.al=r; f.zf=r==0; f.sf=r>>7; f.pf=par(r); return f; }
static int cond(F*f,int c){ switch(c){case 0:return f->cf;case 1:return f->zf;case 2:return f->sf;case 3:return f->pf;case 4:return f->of;case 5:return f->cf||f->zf;case 6:return f->sf!=f->of;case 7:return f->zf||(f->sf!=f->of);} return 0;}
static const char*cn[]={"jc","jz","js","jp","jo","jbe","jl","jle"};
static const char*on[]={"add","sub","xor","or","and","cmp","test"};
#define HB 24
static uint64_t *hk; 
static int seen(uint64_t h){ size_t m=(1ULL<<HB)-1, i=h&m; while(hk[i]){ if(hk[i]==h) return 1; i=(i+1)&m;} hk[i]=h; return 0; }
static uint64_t hv(int*v,int n,int salt){ uint64_t h=1469598103934665603ULL^salt; for(int i=0;i<n;i++){h^=v[i]; h*=1099511628211ULL;} return h|1; }
static int en_idx[9]; 
int main(){
  hk=calloc(1ULL<<HB,8);
  int own[]={1,2,0x82,3,4,0x84,5,6,9}; int ownt[]={1,2,2,3,4,4,5,6,1};
  int en[]={0x21,0x29,0x22,0xA2,0x23,0x24,0xA4,0x25,0x26}; int ent[]={1,1,2,2,3,4,4,5,6};
  nin=0; for(int i=0;i<9;i++){ inval[nin]=own[i]; cls[nin]=0; typ[nin]=ownt[i]; nin++; }
  for(int i=0;i<9;i++){ en_idx[i]=nin; inval[nin]=en[i]; cls[nin]=(ent[i]==4)?1:2; typ[nin]=ent[i]; nin++; }
  inval[nin]=0xFF; cls[nin]=0; nin++; inval[nin]=0xDF; cls[nin]=0; nin++;
  long found=0, nvec=0, n2=0;
  // phase 1 state after [and m][op1 i]: vector of AL for all lanes
  for(int m=0;m<256;m++) for(int op=0;op<5;op++) for(int i=0;i<256;i++){
    int al[20]; F f1[20];
    for(int k=0;k<nin;k++){ f1[k]=flg(op,inval[k]&m,i); al[k]=f1[k].al; }
    if(seen(hv(al,nin,op*7+1))) continue; nvec++;
    for(int usecmp=0;usecmp<2;usecmp++) for(int c=0;c<(usecmp?256:1);c++){
      F fl[20]; for(int k=0;k<nin;k++){ fl[k]= usecmp? flg(5,al[k],c) : f1[k]; }
      for(int ca=0;ca<16;ca++){ int A=ca&7,pa=ca>>3; int good=1;
        for(int k=0;k<nin&&good;k++){ int ta=cond(&fl[k],A)^pa; if((cls[k]==0)!=ta) good=0; }
        if(!good) continue;
        // phase 2 on enemy lanes
        int ev[9]; for(int e=0;e<9;e++) ev[e]=al[en_idx[e]];
        if(seen(hv(ev,9,12345+ (usecmp?0:1)))) continue; n2++;
        for(int op2=0;op2<7;op2++) for(int j=0;j<256;j++){
          F g[9]; for(int e=0;e<9;e++) g[e]=flg(op2,ev[e],j);
          // value check
          int val[8]; for(int t=0;t<8;t++) val[t]=-1; int ok=1;
          for(int e=0;e<9&&ok;e++){ int k=en_idx[e]; if(cls[k]!=2) continue; int a=g[e].al; if(!(a&0x40)) ok=0; }
          if(!ok) continue;
          for(int cb=0;cb<16;cb++){ int B=cb&7,pb=cb>>3; int gd=1;
            for(int e=0;e<9&&gd;e++){ int k=en_idx[e]; int tb=cond(&g[e],B)^pb; if(cls[k]==1){ if(!tb||!(g[e].cf&&!g[e].zf)) gd=0; } else if(tb) gd=0; }
            if(gd){ int cost=(m!=255?2:0)+2+(usecmp?2:0)+2+2+2; if(cost<=12) printf("[%d] and al,0x%x; %s al,0x%x; %s0x%x; %s%s NEXT; %s al,0x%x; %s%s KING\n",cost,m,on[op],i,usecmp?"cmp al,":"(nocmp)",c,pa?"n":"",cn[A],on[op2],j,pb?"n":"",cn[B]); fflush(stdout); if(cost<=11){} if(++found>3000) return 0; }
          }
        }
      }
    }
  }
  fprintf(stderr,"found %ld vec %ld n2 %ld\n",found,nvec,n2);
}
