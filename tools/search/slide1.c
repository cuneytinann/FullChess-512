// slide1.c: 1 derinlikli botta "kayan taş mı" (fil 3, kale 4, vezir 5) testi için kaba kuvvet arama.
// Girdi: mov al,[si] (kendi taşı: renk, UNMOVED, siyah piyon bitleriyle); 3 komuta kadar + koşullu sıçrama.
// Sonuç: 9 bayt, örn. mov al,[si]; add al,6; shl al,6; ja step (sonra or/and/sub/cmp birleşik testi aldı).
// Derleme: gcc -O2 slide1.c -o slide1 ; çalıştırma: ./slide1 7
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <stdlib.h>
// state per input: AL, CF, AF ; flags after last op: CF ZF SF PF OF
static const int inp[16]={0x01,0x02,0x03,0x04,0x84,0x05,0x06,0x86,0x29,0x22,0x23,0x24,0xA4,0x25,0x26,0xA6};
static int lab[16];
typedef struct {uint8_t al,cf,zf,sf,pf,of,af;} S;
static int par(int x){x&=255;int c=0;while(x){c+=x&1;x>>=1;}return (c%2)==0;}
enum{ADD,SUB,ADC,SBB,AND,OR,XOR,CMP,TEST,NEG,NOT,SHL,SHR,SAR,ROL,ROR,RCL,RCR,INC,DEC,DAA,DAS,NOP_};
static const char*nm[]={"add","sub","adc","sbb","and","or","xor","cmp","test","neg","not","shl","shr","sar","rol","ror","rcl","rcr","inc","dec","daa","das"};
static int cost(int op,int imm){ if(op<=TEST) return 2; if(op<=NOT) return 2; if(op<=RCR) return imm==1?2:3; if(op<=DEC) return 2; return 1; }
static int nimm(int op){ if(op<=TEST) return 256; if(op>=SHL&&op<=RCR) return 7; return 1; }
static void ap(S*s,int op,int c){ int a=s->al,r; 
 switch(op){
 case ADD: r=a+c; s->cf=r>>8&1; s->of=((a^r)&(c^r)&0x80)!=0; s->af=((a^c^r)&16)!=0; a=r&255; break;
 case ADC: r=a+c+s->cf; s->of=((a^r)&(c^r)&0x80)!=0; s->af=((a^c^r)&16)!=0; s->cf=r>>8&1; a=r&255; break;
 case SUB: case CMP: r=a-c; s->of=((a^c)&(a^r)&0x80)!=0; s->af=((a^c^r)&16)!=0; s->cf=r<0; if(op==SUB) a=r&255; else {int rr=r&255; s->zf=rr==0; s->sf=rr>>7; s->pf=par(rr); return;} break;
 case SBB: r=a-c-s->cf; s->of=((a^c)&(a^r)&0x80)!=0; s->af=((a^c^r)&16)!=0; s->cf=r<0; a=r&255; break;
 case AND: a&=c; s->cf=0; s->of=0; break;
 case TEST: { int rr=a&c; s->cf=0; s->of=0; s->zf=rr==0; s->sf=rr>>7; s->pf=par(rr); return; }
 case OR: a|=c; s->cf=0; s->of=0; break;
 case XOR: a^=c; s->cf=0; s->of=0; break;
 case NEG: r=-a; s->cf=a!=0; s->of=a==0x80; s->af=((0^a^r)&16)!=0; a=r&255; break;
 case NOT: a=(~a)&255; s->al=a; return; // no flags
 case SHL: r=a<<c; s->cf=(r>>8)&1; a=r&255; s->of=((a>>7)^s->cf)&1; break;
 case SHR: s->cf=(a>>(c-1))&1; s->of=(c==1)?(a>>7):0; a=a>>c; break;
 case SAR: { int sa=(int8_t)a; s->cf=(sa>>(c-1))&1; a=(sa>>c)&255; s->of=0; } break;
 case ROL: a=((a<<c)|(a>>(8-c)))&255; s->cf=a&1; s->al=a; return;
 case ROR: a=((a>>c)|(a<<(8-c)))&255; s->cf=a>>7; s->al=a; return;
 case RCL: { int v=(s->cf<<8)|a; for(int i=0;i<c;i++){ int top=(v>>8)&1; v=((v<<1)|top)&0x1ff; } s->cf=(v>>8)&1; s->al=v&255; return; }
 case RCR: { int v=(a<<1)|s->cf; /* 9-bit: bit0=cf */ for(int i=0;i<c;i++){ int low=v&1; v=(v>>1)|(low<<8);} s->cf=v&1; s->al=(v>>1)&255; return; }
 case INC: r=a+1; s->of=a==0x7f; s->af=((a^1^r)&16)!=0; a=r&255; break;
 case DEC: r=a-1; s->of=a==0x80; s->af=((a^1^r)&16)!=0; a=r&255; break;
 case DAA: { int old=a, oc=s->cf; if((a&15)>9||s->af){ a+=6; s->cf=oc|(a>>8); s->af=1;} else s->af=0; a&=255; if(old>0x99||oc){a=(a+0x60)&255; s->cf=1;} else s->cf=0; } break;
 case DAS: { int old=a, oc=s->cf; if((a&15)>9||s->af){ int t=a-6; s->cf=oc|(t<0); a=t&255; s->af=1;} else s->af=0; if(old>0x99||oc){a=(a-0x60)&255; s->cf=1;} } break;
 }
 s->al=a; s->zf=a==0; s->sf=a>>7; s->pf=par(a);
}
static int cond(const S*s,int c){ switch(c){case 0:return s->cf;case 1:return s->zf;case 2:return s->sf;case 3:return s->pf;case 4:return s->of;case 5:return s->cf||s->zf;case 6:return s->sf!=s->of;case 7:return s->zf||(s->sf!=s->of);} return 0;}
static const char*cn[]={"jc","jz","js","jp","jo","jbe","jl","jle"};
static int check(S*st){ for(int c=0;c<8;c++){ int ok1=1,ok2=1; for(int i=0;i<16;i++){ int v=cond(&st[i],c); if(v!=lab[i]) ok1=0; if(v==lab[i]) ok2=0; } if(ok1) return c+1; if(ok2) return -(c+1);} return 0; }
int seqop[4],seqimm[4]; int maxc; long found=0;
static void pr(int d,int r,int tot){ printf("[%d]",tot); for(int i=0;i<d;i++){ printf(" %s",nm[seqop[i]]); if(nimm(seqop[i])>1) printf(" %d",seqimm[i]+(seqop[i]>=SHL&&seqop[i]<=RCR?1:0)); printf(";"); } printf(" %s%s\n", r<0?"n":"", cn[(r<0?-r:r)-1]); }
static void dfs(S*st,int d,int c){
  if(d>0){ int r=check(st); if(r){ pr(d,r,c); found++; } }
  if(d==3) return;
  for(int op=0;op<NOP_;op++){ int n=nimm(op); for(int k=0;k<n;k++){ int imm=(op>=SHL&&op<=RCR)?k+1:k; int cc=cost(op,imm); if(c+cc>maxc) continue;
     S t[16]; memcpy(t,st,sizeof(t)); for(int i=0;i<16;i++) ap(&t[i],op,imm); seqop[d]=op; seqimm[d]=k; dfs(t,d+1,c+cc); } }
}
int main(int argc,char**argv){ maxc=atoi(argv[1]);
  for(int i=0;i<16;i++){ int t=inp[i]&7; lab[i]=(t>=3&&t<=5); }
  // start: mov al,[si] (2 bytes): AL=v, flags: CF=0 (from test al,al) etc.
  S st[16]; for(int i=0;i<16;i++){ st[i].al=inp[i]; st[i].cf=0; st[i].zf=1; st[i].sf=0; st[i].pf=1; st[i].of=0; st[i].af=0; }
  dfs(st,0,2);
  fprintf(stderr,"found %ld\n",found);
}
