// valform.c: 3 derinlikli botun değer formülü için kaba kuvvet arama (03.12.2026, ikinci tur).
// Girdi: alma dönüşümünden sonra x = 1 at, 2 vezir, 5 piyon, 6 kale, 7 fil (boş kare yok); AH
// bilinmiyor (0 ya da 0xFF denenir), CF = 0. Hedef: k * (3, 9, 1, 5, 3), 1 <= k <= 14 (cbw için < 128).
// Seviye seviye BFS (aynı durum bir kez), son 2 baytlık add/xor/and/or komutu analitik çözülür.
// Derleme: gcc -O2 valform.c -o valform ; çalıştırma: ./valform 6 30000000
// (6 bayta kadar tam arama + son komutla 8 bayt). Sonuç: 8 baytlık 4 çözüm, örn.
//   add al,14; xor al,0xD5; aam 9; or al,1     (6 bayt ya da daha kısası yok)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define N 10
typedef struct { uint8_t al[N], ah[N], cf[N]; } St;
typedef struct { St s; int32_t parent; int16_t op, imm; } Node;
static const int X[5]={1,2,5,6,7};
static const int V[5]={3,9,1,5,3};
#define HBITS 28
static uint64_t *keys; static uint8_t *used;
static uint64_t hst(const St*s){uint64_t h=1469598103934665603ULL;const uint8_t*p=(const uint8_t*)s;for(int i=0;i<(int)sizeof(St);i++){h^=p[i];h*=1099511628211ULL;}return h|1;}
static int insert(const St*s){uint64_t h=hst(s);size_t m=(1ULL<<HBITS)-1;size_t i=(h>>7)&m;while(used[i]){if(keys[i]==h)return 0;i=(i+1)&m;}used[i]=1;keys[i]=h;return 1;}
enum{ADD,OR,ADC,SBB,AND,XOR,AAM,AAD,CMP,IMUL, CBW,SALC,INCAX,DECAX, NEG,NOT,SHL1,SHR1,SAR1,ROL1,ROR1,RCL1,RCR1,XCHG,MOVAHAL,MOVALAH,ADDALAH,SUBALAH,ANDALAH,ORALAH,XORALAH,MULAH,SHLI,SHRI,SARI,ROLI,RORI,NOPS};
static const char*nm[]={"add al,","or al,","adc al,","sbb al,","and al,","xor al,","aam ","aad ","cmp al,","imul ax,ax,","cbw","salc","inc ax","dec ax","neg al","not al","shl al,1","shr al,1","sar al,1","rol al,1","ror al,1","rcl al,1","rcr al,1","xchg al,ah","mov ah,al","mov al,ah","add al,ah","sub al,ah","and al,ah","or al,ah","xor al,ah","mul ah","shl al,","shr al,","sar al,","rol al,","ror al,"};
static int cost(int op){ if(op<=CMP) return 2; if(op==IMUL) return 3; if(op<=DECAX) return 1; if(op<SHLI) return 2; return 3; }
static int hasimm(int op){ return op<=IMUL || op>=SHLI; }
static int immlo(int op){ if(op==AAM) return 1; if(op>=SHLI) return 2; if(op==IMUL) return -128; return 0; }
static int immhi(int op){ if(op>=SHLI) return 7; if(op==IMUL) return 127; return 255; }
static int apply(St*s,int op,int imm){
  for(int i=0;i<N;i++){ unsigned al=s->al[i],ah=s->ah[i],cf=s->cf[i]; unsigned r;
    switch(op){
    case ADD: r=al+imm; s->cf[i]=r>>8; s->al[i]=r; break;
    case OR: s->al[i]=al|imm; s->cf[i]=0; break;
    case ADC: r=al+imm+cf; s->cf[i]=r>>8; s->al[i]=r; break;
    case SBB: r=al-imm-cf; s->cf[i]=(r>>8)&1; s->al[i]=r; break;
    case AND: s->al[i]=al&imm; s->cf[i]=0; break;
    case XOR: s->al[i]=al^imm; s->cf[i]=0; break;
    case CMP: s->cf[i]= al<(unsigned)imm; break;
    case AAM: s->ah[i]=al/imm; s->al[i]=al%imm; s->cf[i]=2; break; // CF undefined
    case AAD: s->al[i]=(al+ah*imm)&255; s->ah[i]=0; s->cf[i]=2; break;
    case IMUL:{ int16_t a=(int16_t)((ah<<8)|al); int32_t p=(int32_t)a*(int8_t)imm; s->al[i]=p&255; s->ah[i]=(p>>8)&255; s->cf[i]= (p!=(int16_t)p); } break;
    case CBW: s->ah[i]=(al&0x80)?0xff:0; break;
    case SALC: if(cf==2) return 0; s->al[i]=cf?0xff:0; break;
    case INCAX:{unsigned ax=((ah<<8)|al)+1; s->al[i]=ax; s->ah[i]=ax>>8;} break;
    case DECAX:{unsigned ax=((ah<<8)|al)-1; s->al[i]=ax; s->ah[i]=ax>>8;} break;
    case NEG: s->cf[i]=al!=0; s->al[i]=-al; break;
    case NOT: s->al[i]=~al; break;
    case SHL1: s->cf[i]=al>>7; s->al[i]=al<<1; break;
    case SHR1: s->cf[i]=al&1; s->al[i]=al>>1; break;
    case SAR1: s->cf[i]=al&1; s->al[i]=(al>>1)|(al&0x80); break;
    case ROL1: s->al[i]=(al<<1)|(al>>7); s->cf[i]=al>>7; break;
    case ROR1: s->al[i]=(al>>1)|(al<<7); s->cf[i]=al&1; break;
    case RCL1: if(cf==2) return 0; s->al[i]=(al<<1)|cf; s->cf[i]=al>>7; break;
    case RCR1: if(cf==2) return 0; s->al[i]=(al>>1)|(cf<<7); s->cf[i]=al&1; break;
    case XCHG: s->al[i]=ah; s->ah[i]=al; break;
    case MOVAHAL: s->ah[i]=al; break;
    case MOVALAH: s->al[i]=ah; break;
    case ADDALAH: r=al+ah; s->cf[i]=r>>8; s->al[i]=r; break;
    case SUBALAH: r=al-ah; s->cf[i]=(r>>8)&1; s->al[i]=r; break;
    case ANDALAH: s->al[i]=al&ah; s->cf[i]=0; break;
    case ORALAH: s->al[i]=al|ah; s->cf[i]=0; break;
    case XORALAH: s->al[i]=al^ah; s->cf[i]=0; break;
    case MULAH:{unsigned p=al*ah; s->al[i]=p; s->ah[i]=p>>8; s->cf[i]=(p>>8)!=0;} break;
    case SHLI: s->cf[i]=((al<<imm)>>8)&1; s->al[i]=al<<imm; break;
    case SHRI: s->cf[i]=(al>>(imm-1))&1; s->al[i]=al>>imm; break;
    case SARI:{int a=(int8_t)al; s->cf[i]=(a>>(imm-1))&1; s->al[i]=a>>imm;} break;
    case ROLI: s->al[i]=(al<<imm)|(al>>(8-imm)); s->cf[i]=s->al[i]&1; break;
    case RORI: s->al[i]=(al>>imm)|(al<<(8-imm)); s->cf[i]=s->al[i]>>7; break;
    }
    if(op==ADC||op==SBB){ if(cf==2) return 0; }
  }
  return 1;
}
static int goal(const St*s){ int k=-1; for(int i=0;i<N;i++){int xi=i%5; if(V[xi]==0){ if(s->al[i]) return 0;} else { if(s->al[i]%V[xi]) return 0; int kk=s->al[i]/V[xi]; if(kk<1||kk>14) return 0; if(k<0)k=kk; else if(k!=kk) return 0; } } return k; }

static int finals(const St*s, int *op, int *imm){
  for(int k=1;k<=14;k++){
    int t[N]; for(int i=0;i<N;i++) t[i]=k*V[i%5];
    int d=(t[0]-s->al[0])&255, ok=1; for(int i=1;i<N&&ok;i++) if(((t[i]-s->al[i])&255)!=d) ok=0;
    if(ok){*op=ADD;*imm=d;return k;}
    d=t[0]^s->al[0]; ok=1; for(int i=1;i<N&&ok;i++) if((t[i]^s->al[i])!=d) ok=0;
    if(ok){*op=XOR;*imm=d;return k;}
    // and: need t subset of al; m: bits where any t has 1 must be 1; bits where al has 1 and t 0 must be 0
    { int must1=0, must0=0; ok=1; for(int i=0;i<N;i++){ if(t[i]&~s->al[i]) {ok=0;break;} must1|=t[i]; must0|=s->al[i]&~t[i]; }
      if(ok && !(must1&must0)){*op=AND;*imm=must1;return k;} }
    { int must1=0, must0=0; ok=1; for(int i=0;i<N;i++){ if(s->al[i]&~t[i]) {ok=0;break;} must1|=t[i]&~s->al[i]; must0|=~t[i]&255; }
      if(ok && !(must1&must0)){*op=OR;*imm=must1;return k;} }
  }
  return 0;
}
static Node *nodes; static size_t nn=0, cap;
static void pr(int32_t idx){ if(nodes[idx].parent<0) return; pr(nodes[idx].parent); int op=nodes[idx].op; printf(" %s",nm[op]); if(hasimm(op)) printf("%d",nodes[idx].imm); printf(";"); }
int main(int argc,char**argv){ int maxc=atoi(argv[1]); cap=atol(argv[2]);
  keys=calloc(1ULL<<HBITS,8); used=calloc(1ULL<<HBITS,1); nodes=malloc(cap*sizeof(Node));
  // level lists: nodes sorted by cost via separate index arrays
  size_t *lvlstart=calloc(maxc+2,sizeof(size_t)); 
  int32_t **lv=calloc(maxc+1,sizeof(int32_t*)); size_t *lvn=calloc(maxc+1,sizeof(size_t)), *lvc=calloc(maxc+1,sizeof(size_t));
  for(int c=0;c<=maxc;c++){ lvc[c]=1024; lv[c]=malloc(lvc[c]*4); }
  St s0; for(int i=0;i<N;i++){ s0.al[i]=X[i%5]; s0.ah[i]= i<5?0:0xff; s0.cf[i]=0; }
  nodes[0].s=s0; nodes[0].parent=-1; nn=1; insert(&s0); lv[0][lvn[0]++]=0;
  int found=0;
  for(int c=0;c<maxc;c++){
    fprintf(stderr,"level %d: %zu states (total %zu)\n",c,lvn[c],nn);
    for(size_t j=0;j<lvn[c];j++){ int32_t idx=lv[c][j];
      for(int op=0;op<NOPS;op++){ int cc=cost(op); if(c+cc>maxc) continue;
        int lo=hasimm(op)?immlo(op):0, hi=hasimm(op)?immhi(op):0;
        for(int imm=lo;imm<=hi;imm++){ St t=nodes[idx].s; if(!apply(&t,op,imm)) continue;
          int k=goal(&t);
          if(k>0){ printf("cost %d k=%d:",c+cc,k); pr(idx); printf(" %s",nm[op]); if(hasimm(op)) printf("%d",imm); printf(";\n"); fflush(stdout); found++; continue; }
          { int fo,fi; int kk=finals(&t,&fo,&fi); if(kk && c+cc+2<=maxc+2){ printf("cost %d k=%d:",c+cc+2,kk); pr(idx); printf(" %s",nm[op]); if(hasimm(op)) printf("%d",imm); printf("; %s%d;\n",nm[fo],fi); fflush(stdout); found++; } }
          if(c+cc==maxc) continue; // no need to store
          if(!insert(&t)) continue;
          if(nn>=cap){ fprintf(stderr,"cap\n"); goto done; }
          nodes[nn].s=t; nodes[nn].parent=idx; nodes[nn].op=op; nodes[nn].imm=imm;
          int L=c+cc; if(lvn[L]>=lvc[L]){ lvc[L]*=2; lv[L]=realloc(lv[L],lvc[L]*4);} lv[L][lvn[L]++]=nn; nn++;
        }
      }
    }
  }
  done: fprintf(stderr,"found %d nodes %zu\n",found,nn); }
