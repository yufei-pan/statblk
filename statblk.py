#!/usr/bin/env python3
# PYTHON_ARGCOMPLETE_OK
# requires-python = ">=3.6"
# -*- coding: utf-8 -*-
"""
Gather disk and partition info for block devices (Linux and macOS).

Run embedded doctests::

    python -m doctest statblk.py -v
"""
import argparse
import os
import re
import shutil
import socket
import stat
import sys
import _thread
import time
import traceback
from collections import defaultdict, namedtuple

try:
	import multiCMD  # type: ignore
	if tuple(int(x) for x in multiCMD.version.split('.')) < (1, 75):
		raise ImportError('multiCMD too old')
except Exception:
	import sys,types,base64,zlib   # noqa: E401
	multiCMD = types.ModuleType("multiCMD")
	sys.modules["multiCMD"] = multiCMD
	_SRC_B85=r'''
GhUEUl[%;VZ68qsHA2<M;P.\(-:F&tCP.B-\850QVd-[^ZMR+40GFgc(fM]L+>'WoRW%mT48T0ZHf&@@?sdC>8N*_s!C04VeMD:3+p*V66q0X87Rfj:r
8s1JgM6]FUg-#1(*A.YjlUBiph[,r?S0m!+Q&]kMt&VAY>86[F]B^I:%>LD,a7>;?;*9=E`'Bnh=8T4.G!h(1+D1s9sNP+Qh)[e+)fGfjf2FD2p6?LXH
I^g<!AR[Wj@!@&cQZ,jZKNbe&</Q2IlNd=dP&qUtVEAf#pW^<Cq=9,n(<5fTbPfZ<<59`Q<AqIW)Z$Sd2;2Ph?0@r+`ZF6d'fuMKK*LARW@NeJI1NSkD
DABC`G(jQ2Fe5'rJXIJi4U$P.T>?QSk:#D^(3bj4Y*!UU1?WpK"s0E65LT=r<qI/N1*pQ&[/T)i2&Xg23UQ4Kb:P2@Qma3/U%s"mD6)eBn7n+VuO]U+-
FqXKakNo&j#s-0XDmUUUW.d'57^3_etLB%8/]@!Pj_qu#G5(<J<)LM?k`d$`CbL:K1Fl[CE:!,5`(E5Vb-(4@;:]HYb:!tcs4@Ea9M9A=a/@O_$$q4]A
N1iUW?Q:(NH2QskC&[2To9V,qn3l.rr8\mr';kiQn_9rpo2h"1r''.<lX$*HPHu[=[aQOMIX?I,A!ZJnn[p@Fnn6#=X-^lQrff"8mUCQMA6HEG<oliem
I).7\(<:**$$-ahnOX9p/M3[NsJg8kl9%g5NI<=r&P5W+5]83oBaS[:FQTbGst0nUH]b^anBl@Z%XH)HFg376"T@i&HE04nG(]2YF`Eg$57g`ds&i^$0
1[6in^K%"_Zk1]\0A2/\6a:H0k)tFBWKq3OG>0e<W>tmWn_J61&ls@^A*IV\+s^]>^.`#;bV^]>[nWF;g-oLElS5P&YZ@YNRP%6P;Yi=Di_SPeZ9=l(\
19(T-K>Hs%33).u+SZBOc3e359?!3*d#!;Pp"S+r2kL%s?q0C!uXo=+A\h+#jo4>63sHsF@/MZQn,qu#Q>+-Lqu1"7o!`l$+lmhR"N(X#65h&$\"UJJ2
bJ31&>?deDTc%g+=:,W].*10^9?7ps[2+%([)LbkM]%(O*QoYP[&FbL/+-\bIlg`uAL`#=R;&iLNMN<s1[>B>\/s"S!i(JP:caO'@`mQUP=LFOu8*aK_
JXo6gq0'J$U!49d`T[D%Xp>0-o)a.I2YlV6h7H,Nkp.<X"Yt7.6CZG5(4;'QL>"foAJJVQAXn[>`T0BC9)pj6LgY>Q$iQ07OK)'`.`BlKfPK/t5U[.V'
L'BPI_M<f^[3WM?hN?L/;#<tkW&onH/.c$e4+NSh*T-`5RnlhLsS`i0q'eLR6NHXgTR9#o"g(uBb<f<\OK,dehZU\2MeRdc--(2\lc'Zi"OJJ'eC5BB-
1nnq6d?_o)q)h+`a:5)6bN6g_>9g8-a;T`<gK.kf>2,\tYXP=%*tH65s>OlL7QTB`P8jh2pN,fsEQO(8oNIBm!9jJ?:s?@r?MEJ`k=3Z^)*pnR'3GNi]
r&C;0l'?7\%m/[pWe,8o>Z5:tKkoI\[]K'_$tWr.I"N(G_+Jg+K5CP7nu[2tY7$b\JKNt)gDrcQ$`EIst8<[h)#T^N.Y7R\<<Cs6iVEprONP`L\SYOR<
\#[3)F:5EF&CW/X7?X[MW<A&eK(R$$mOp9]n@%JV?Hhj-iJ'NUF]QjAP34lJtj3='+0,"$PjkFQ]GIkWsTKm5]*fc#u0O/-aORS3,WEj(^7#QE7_Ql4X
%r49[9JA[`n!`k1N-kB5r(uH&`j#4lKgA+pJmMbLBE.c%oo#TC\mclCn127Kk!0s')lPCF]8*^VLR#."jEUk@e-r.VoCMK])Q3A]Q+'G9#F*;N)5dmcP
S7KXQeP4m*19kF8Ft"&n?O]K%$82af:*ak0IIN-RX.jAcu3r<Ba'JVag2Tk<rT4g\s;EYc)(/0[,n4,Jt]@i@7&HWEB<2;&CmLW;T9YBW`RYm6!YIj$s
#Z;'!0+;AQd6T!=G)h'FHb9`5Q_d7%qT$I'X.SR;jdMpdL@>@l>32i`Mm>(20?P/j.nGha[a(FEjuW[#I1uY*2"]W39q9IBnUr1?s48"TfTl7l"b,7i:
JPOMR3U#cKN`fG&Me#'J;#*a6DEMtFBXnhElI5J':1aRi=6,/t/LF2)ilBrLE+@:I((@WTX+:U_J'K)@#3n(kS\4JG<OAjJ]ph5+A_*]#oTfEFri*Rq*
Q3VnELJU-;gE>sEQDOn3T(f&`./2tFo#Z0q4I`^_`[>F*%*cS9-_-Q%/0m&<$rO%cN#4lk4<7u6!0+_."C^`FM)FRZ7>-<M>/@_EPf5\A4F5\1Ca7p75
A=F7K]8-&kZi)!`Xs[$QdN/1q*X,X@?an3QOUFGfr0BD<#KR9.QQtQn,@ue<IcqGo9JNr=KkV*An6MLfiH_h_0o5<&$WL=IpF,GJeA=6fG5pU.>Yp^nB
T5M/IkmVATaO,[oAuj$NF)ssg:AgbfE5*l3W?u.n9Zm=&!K#l@AULRrcME\pcDbgia*1f[T.mK.Vp&*W%=XB'!*LDC(dNlOX_!C5^9_&P.CJRC%9elU$
N0Pbi!tr_9+S1b6cfrL4=ktF,QIaE[!B5d9fW[82C#&6ieg%?gSoM=#B%s^6f<ND?'(B.SDi^l.d2#q;Vgoi_#G?;SQ'p(s-jWcu7K>SdW&Y$Vg+<b6%
_\/osQ@d5H_iN!mkbe7!@K;A><889;^]A<7c!;)]qD^7;i+n.7X.G+03Aiq7JG\7YgEQQi9BVq>Abbm:1YoC8fh5gd@cI7O#l1hRR\r72la?prV$9QG\
qMIM;1=HnQ/*#@;g/G?^H++aTM@;q7UI<kB*JLCi$MFQ&+DK);41$jaknDl>uYXAop`S]0reA2bUH8.$2_?P]t%1A[mDi)^M:I?JL3GN@?'"d="(rk[3
S4%?eE^9jFB>EbFJ5's<#%2qbb.<"am\LB-:4P@ip(RCL:iA]]'NXi[l_Qd.44s)C"qd82Oa%*pFFh8eHhm3$a04BN3;Di7en;;K<Mj$^B>kk$SLEQr!
-c:b?0Tb"ar=Y4WMgN8o_C'qC_eDT$?//N?'2P[m(m;F/5ZciF59^,Z!FEc)FS,c*hk>XMk1?"K6;7dbUnBqP3KK,6"%D\0^DSjItX(QI2Pa31D*[L'X
^Y3&NhMi0fE:15ZE&s0/'6=k+_VaB>U3lO=jZ9:s*/mO[.68i[?kJOmkmj9Z_7<TTD`T`1LFQZp@BXO&qGF_;i0V/l^pNeV?<hfoa\I%XnHuY5o(Gbpn
CCD4m.)E`K(ji/epU3:/@:5MSTJ4&15Bp-`/?7Dn*tH_r4-%kdl>@jGT,S++J3/kEpU'$0dkFJaq7:>=<L7_:\9,R(RH(c,)6q^68Qe.?@f%61F[poA\
)B_Q>(BI)ZNe'PapD+l09\CUFbe@V,_+f0Mml]gZ\<esOG2Me>(hj(EJVLi?r#@9c]5Y.J?Q1O>G&Lkc2MaA*,Mm%_+Hj!,u\+9r<Q]`iQ3;hq"gW9Gk
\Y%%\G0RusQ9>f8!&D:uQ`P7H<jZK!\`.]_\o7K>:RO.RG5V*(1gWaXV[Gf%K=H2()_Wh?,BBf9:!gmI[XJU0When![P)cic$S;NbTfuD=#i/\i=XIai
5u^8E^c=FXYkp.ei]:Nh95(=ML?li"n5$M.UlSq)-j)'--1Xq/]e4fOjL.L"MmGM,%#WE<SR.,hjf*L5GcVcXN<dYA+3RCPtDIdMGdFDrmL,.N6UFbR(
V%U]^,>8b`7]ZRM90RFuht5W82%6dc*mC;)fFHYVsFb2Kr%agVET_TX#3JM4U$`C-KAE6*s*QI>9)]/uIt)`V<tM\?bjrGG^<&(5>u@1,%I"F9po@YTU
d210ohtP;='jhF3NpQ)>Hi!R)ro.3lu;ZU?cI(d/&R:G7s9WNFNQ'6+o4,DocA%)7U;n.q;pfX)aJet)ObW]`<;:TbfHon1Y=L322f%N6p@.;KN0M'U$
Gfa>_*O:Qt#.Df2ppR6j@CT2&,hc=BM&CYe\5pE@',#>BnH&:>I`=dFr/5]9<\ksM#jquGF%$HbYLuO,m5^K-o.9JV!$jL1uin=l%&I8n!X":%!r`+2,
3M2%L*(sIBblL^eSH_FG<%urUF]>+dWoQ39J`Nk^<@'WUe+F>AFB2%d,R77W\_%_.)06;8$`SiRFpp5PQL[;HL2g=.O<L=ti^AMLT9X2giWRRnE]aWL-
P#a\[osTSnmb#X"7p&&)/d23CLAJ0%FY[T<2=.Qj\f&5ja2d1";02._jY."@XfFiG58GM2Po,MlOpp9LE2,O6a1^;iXUA$^pfC'PMm#q*KUo.o+KAqJb
.:)KM71q(U[E_4)/?TXmlu>ASpePgZ-Hon^9\)We0lUW2fBe_^cW-p9R4tNiPN\kg9Kh.2."f3*B!01TNt93_`d<BRu1'=V:lJNO)q$f'r/Vp,[qfG-K
7%IJe@Af-i%*o>4+"[;ND'\<g!:9uqErLh(LH\:W#o)AaQ7'7IK!^+U8*aqaN<jN2GI@,9W(![(r9dk6=3N4)5S8?u2B+.6[XrH+*l^%fM*kOd:;,KLV
#66WJ/asLIa52afD@qb#:BA^D@'@Rhipt@$iMl3;-AJCUi@&!aY*WpI::UV5,gMP!GHhm!&a%qb&kPsl&B5d.r^ud`;X-_/)+2*+D-GB2P[Vrp1q[1*;
%Ln^kkuo@R7sq;dKbdoFkOVNZ@nfoN$g-!)$[&]_XQl#S'QFH]%LdCd7M<0p7P@?pN9gfaP5fZ/H9`rW+YU$5J!rB2eY_<U1hr[,hmMYjZ<MD^XJ:jIV
"aqn'f&\%&Oo2BejYbnrRU@Z=p$YR8@\@j$$*SV=BD]>-c$JF"$&0a;`/ssdE$ISbB%oZ4_sK,PlRMAP%Cuq&kG#6(UMJqe>pnoVaNiTB[q<)EN`1k2T
7-5?W4E7ZiY550\u.#4t$s=]HpUr[;NOB(*EL\/;$-h/f0_HO2YW;fig7A/c^;^,oEi25c2f;h6,FHp%Xo)`^7uYA/Q`S4*e!SMYUN+M*]>.A3"#&>t&
34;A224:&Ld7`&T*N]2]Y>k?14r!?/rY^eSStZ^*<df^;m751[)s$K1^p4YVb)gS1-a.;bX\cH2G6UAj6Z*K3_h.u,U-;Yhn((pEi^_EMCpr^n6I1&O6
9PVR88ffMJdKS^g2Ig?]%g@F5CF-@4mEHCB35[JjI'A3=<04:b_'X$.g7h1@i/N#\n%4'"I:,70K9gpnX01b93oF9sLeTIr!'&jI)of^_.?06(X=i&$0
[`.Z5/RgKVY)K?t00T&K/2Q%@nn!!2ZlI_nc^PI#]c$38\"%n/.G'EI)L=<En*j'<8)JR1rC"`G[!cNE__e(V/!o*9SVd9e&j2s=SR8p,&*ZdQ=-i3Vj
-u(pX%b+)@,\3MX;rR%cBI@1?I+LCIbre@]oS.2jVFk;XHj<&]M+?sa!6Fok)U3$D23qrEb=9A*qJd@h6(Z4\!:]*Z*:#1PKHM"1UM:6)\lleA\j*KUf
3\sHoHiJ4DSWl2WqsH>n;cHSPQa@JH\_r*qi(m+"bP_*KirSJr%"m.#-%M?DioCaHOXo<+N5@8(>753`WKmRqh(1D\(lm454G]6T$0pUGS/sWSg0'>aS
<n;.\tui:hX/?W&:pn-3pjq=6m].a[F=Fi_'@f4iu:jCZ_Q[%.\jZ9/)59a2qJ"kCBW(h"WWC"q?<Wo.E^(Z'_3DB!tMl<GKp>te3peZ:+RF["LG`rfC
KGn2?V\!m\u18ARg;J+&c.AuZ'e#+LJR$frA2/$riA$)u6^!Z])7`>QoAV&[O7?+8p]pY,`0&?+6V"\+g4EHj?jNo,HjIgcA90c6#+n:mq6@Y4Io*a;t
d%_M*=;7cT"Wr>bQ&D#fn<JQOq>fG-;H7"61j?@6>Q/6BdnTE<_o0bj0`>L^*tWs_r<&Ya;2;]sZ[G\MZ*F@P;PJ[OY);QDUi?1V[CaEpB!P?fWRmFGr
/IV?osqD]n=@Hi=]<f[WU_Sd.jJu-m-UtBps*Y*53[r^cb,.p'ADHm01h,pNC?9`A.aq:6/'4`Udb,;Pf_I4GQfb_Cr)VbU26qS\gp#+>@&j_hKG`:)0
%'*gB+p]@+FnH%W>9F(MYoo@7*:hbZLQkEsS'WO5e@u69$&q:i\9KX[lp0(\4-aSQmmAEZiXb%nl7YGaDHE/@699(e:1\9JfA)LI]S2pJT8u;X8jQ<+1
8P<lP[@%7a>CF8=t>fTa:4\hB9u8sfqo<eMk`#ol`lGO;`0%PsK'3P.If_7iDIrCaHQ!BL-i>L'-'VlRm4"D8g@3*RN">-k7Qq!CPiJ>j&ND2SS1ND.i
>h"p[bdc3]Z+rrXQZPc0n4k[!i+<e8%r^kZ_+=H8j"3+Uuk9&bBU;)O:(_>,jc")Ko#eBH?A,N^ROc<b%p]FLD(7FRbm%Sc`2;^Z%;R*[NE0m[X9UI**
fkYVMVa#.^4gbu47\%qR&lHJ?RIl1,d"6#ESJVLKZ09q^amo&k%aH*$)Uk;TIEu&?--_Xal9a5g5!F1p@5e0k`4+uM=h1fBnnUdeb&hq&bPE`hc0gULA
$3^QI`KegB1p"/NG!'-%6YcH3%["i8,T49!>+QDjdOCg(\Im<`c2]1nu]1>H&LIm[5H7cb]t`1:nC-J9qRX9cp]7@MPnaGI"oXAZQ<WJe2iG]d7H`ooC
H'kCs8U,/K,9-lZ][Q6p3"I4m_"DN2Rm$UtR(9n>f#ra/QdcO+MdF!\NSt_O3A$>:5.u\.0;o1hpiKj,5s<bP"$ebm[d_,se"`Lu.-1RUf@->#3@=i;$
E)RkJ@Z[1+'q1mBP0CgL.[)C?!NEmj2o6g@<c3`^=O"i&iu9/jp$&eIW"RNtnG[C;8t4Bl5&!"R,l$PD?FFCF_L;JL/5au$0*5F/=YX!oYZ>-/]J/QZd
I7Q6KnB1"NF/rO*iXr/g+(>I@L""&)'`S)ND0?cB>AEY8@c'NMYdTNPJ8k&[dEt/#td''f)ZXkR3Rip<4\DG2J""fkL'=n5u2lDTlI05=\c"^+2G"IcR
Po-%X\.iB\TP+^NmWGANrArDgDokE%<--olBAVe58h/FdA<jY7WqRg.5bpe;BFA6cK7pf&b6F;7pn(D>n;OoX,59V'5iK3H>hIVA!HV3'p?kYr/K>rq)
.9O#D;M+7[lC6PbOjV"+4&5b5YgADR<2dD59//&X;!6#g9SiNZ<cOEViDl<Ds&(m,Epd^PWN'\efK>Ek<l9Ig4Iamg'cVK"gsmX,gFcL93<%99TH(Ae\
f<$i9[I9DQ8($caU]QEr7M`io=dEHiRk(#<iMN!W9^"'P>qCNc$.PUYH'f$;#K=FF-OQ3])$,Jn]%Xl6#`KKDm:0]&na;Q.2t2=pD;$1!M`:kZ96/pS\
C7r.@N9(8Y9-3XSX_A\KXP$*[e7/$5#o,J7X\(U*:n\,g%PSJEji@bO,YA&8N>=4g7ob785Udi5U(ZD%HdE`UVV/%%@dYG81MIf@h=.2Z?qp-J]pBpdg
Im?Z..Z5i(;j*%>'*^L8H6<o'r#@#rVV+aXm1=8_K7_2_+RLf'(S!%Y$6>>3uO];a[N\l'uoeCdQ!S5tn%6eI&4hJ`8S<5$,2PYsg2Bc@cV\r]K0=[-(
_+-=Ddd@WYqc@@_]7R-9e*HrJG6_"W+0f4OO-5Z?*qNQJ+``l&oi$"1)1NgIE`?hqAfajXUVo`T$:jc$[3>Ie?2'#L/%[Ps.mC7W':R,8"mq?^rcGchW
tfA'2/10b'%I-331d>!`b>BM<`Fmrr!jS*ql43_gLn0*KmuFi.B8"0V*9Xcqsc:D-iG\-]()3#:,L<Q".Z>n[r@u[kQT#r3_C:3SG1[\&4u9l_=Rb:d[
[pO%Hkc*n]9`-e/?onN'Wma@<!Ia=JBA,AL&_sn">ML$+JUW'XfJdd2</12lgMTp"4TcS5!CA\uaeY/k?CL3h)u>FM4BL\m^'kFei3=l5PJBIu'`0bbG
bFYfYS(S.q5OAZN6efJ7)&>q\K=ll29&$1mV4N.ka;$HE;eU;oct#)`qU^AS\D1ok@*s/Sh@aj]I8Ugl$q)+09'@Z/U!c9m)HG'uG=@VPUjrAMBW\uYL
E\t.3]"0N;.^`WQWKc9[UkDt\]jF;RQqWW"Nmoi(-4@LmBk7RaX/Im,Xj;OEVf%nC^=@[p79eoH9btgL?;kkS@M3ul\)9k[X+kEFN`Sktr48:jI/)Dak
0gp30(^U7P;'$]+GDK">BtMTmW[8ss<NB?%%U+^N9l:tegRJ''R6/E&X\tp)WoLlOVBu!)ThTPk(3^.d6p8*9^trO[VN:lo8B]8tR!jg[ZF1"XeB-Ben
NQ!<-3$C3kfYWnq!:Z*Phbj[U-!t$DX[?U[0Mo,n^eg[/+u&Kd<-F+hfLnj/U#jLmriSB9!\(Y1`7(+BPTG3gBtH_%]%GrB6r&GArF1KIF21Ked2K($/
.$'ejAjlc*CkL$-'FdRaRX"39"%)Q,2m-!WN.!"Yla).T.:48(1ZjKrq#)oM'smG#Fd?PU0a:1S357>?\A&PKoZ2N0TuC=orU6m8;c?"!m//ZULL`]ro
fk1oOgO8_["MM<u`TI"$kn)2q"(5oMdR3A+'cEV->b-O"9f!)DjPfCBfU5H01O&BXmTLK^)%6iH^T5Hq"ThoskY9HWtCA'(h/3S\QKN09JE-;)5kTSoC
k&8P+]#7"KG,C&Dca/C_!4L-ggBU!7jNo%3`8%?iu1fo$h*oLkdj7"d=HI0\#O9"b[5[P;b)ggp1Uj[2W[/"SKECBN;f".cSS,[SCDm@DC90&_-K*@'B
5J/M=T<-5bZOJGu'b"!$<8LBuiF1&;X1$-t3]To0N(P*r.s@u.K&kBDr8$i0YOC@5lu^#;qQ'Lko[N>ZIfBPBd)n5PXZq-]s73XS?[ORfob,$:ZkFgH'
.cgO5Y*#>Eb)lU'[TTe[ZTIhNo.\J_4f9<@?JM+WR^gc0:,_'n[us@`!?!U5_*G3qii`oQ/<8SPo[<Xrm1n5p5%LSQelNY[h=4_6lLpr9fT7&8CMl([t
2F4&7?5KcH<6C90h2D%:!fF)i%nZI;b<<o4@*d"D$fQpZh3`mNVuBlSpoTkL2CNdH?_'dJA6YD<u?I+QuO]$;EMql3l.@0.5>Hg7S]\Ln]$.;8Oc[NKb
*eLBtO:7urfFSn?sap@i[C4;lHIFYPn<GN4h6=Q4+ieFuFHZj,X9q!M<d8I3Y][[`)oI!gAu*N/iQc1$(fdR#sk2>`dZR%,Tdf>,HT-35BH=Gm.e-@59
!MuLjA9/e7p(JEQ_JtUufG/JQ$CKg-eU.+A5@KtqkH8R<MHRt.D,"Rp`0lM5pBr#qfKl/=rghtOf5,9L>D.rKn],YleCG'd8!jZG(jkgDI&;<"4jT+5H
P;A<9eeOW;U[hl8QJodsa"(PeeM;IU'ZY_Z4H9Y3ErSYESd.OQ%4L3IjMf`N=:$C#bp,_KUJj$l8.[>d+dM`m-7dd?g\Jd7G8(QAZWsWL5"PXbZ,1EH.
QN)1i"IX\OCk#enbgr^AVI?V"Kepq`ki$/R5mSPHo`3S<3F4WM[8-l-?9-Nor>/@5P0>tm`Z<Wm+u@*Y7AIS3gB0%4Jl8@=9^/5FclKq!keT0"tGdV75
T(]&uHQqaO58?hA]u;&,RUOmVgR0TkkQP]KCN1-:&d(Q_F:"G#7Tl,Y)2I<)"IXB[+M]n.,(/bSm"oDp-PshX:?'"_d(Bkj[>>h[9Y$3Sih#;*%=95)o
5ErU+HZVo`$(2Q9#E]&pTXmd&H*QeS%H$j1GOIe70>#+nrTV_uJU'J[L(2"ktohm46u:=ak;XN%.+<\2p9>t!Y&bB>K:#a#J##"];<7\YX[hu;>dRdFW
7PXeNn*%kg2ZBV&Hom[].>-qqpaKMJcjp7g_!<.%2<?0+sf1!TIq)56dnWb#j3i7;lY#b3[Q)cn&8M^f:Q1et7RU%VCD[ehr[1W.=bL0j>#*6q<`S+W2
>pgGqB$pK`^:YR'.+@nd@<Mq)h1b,9f!+.Ck37%(Xi1I`N2.0/PiD7'qjZ9g$?T*-\%Gm2'hZ*`!^s%gh2rujT6sjT-Xf55mb`MD62jXC3,2I7age:Ca
9spCo8K(dB>)=f>1k`P6t\1J"W"^p^o\#4SJ^<6gMBrq,kD6V4j6Fgm1OWM1u2*G.@OBMo\ETWe#!WX?"5TfJq!drF:'1in8>c#&P,bTe/!*[<<[a?"@
D22L6:HleHBZ;"Gl`[W&k@VE#SBD.K,ALAR4]*5]R7AC)'D^`l7Y92[Cmlbj5\-UR$flFccUpkRT?'5(B0&44R=/;MZFF<5>0mG%d.f^#tj9VCbbTX_U
L^Y@)\OdUMo+'XTOed]Z8;L:oODL8>[<_oMs(23g*bW61uZDEGW>af,IEVC*=G]&\pm+2I\1ke(%-PBgP6]i-b`/*#Wkj*f]KLZog<N=M/HpW3ZK)u\+
eE]^J!G[r-9@XH%bg%/r5?<(X]N?dqb1bLu3ISmK_MVMgobs03*Le?;>Or]OLZ1>56a"%%EE>E#EYo"SI8NQJc#9k,<"IS]:=U9M;n]rISg`QY)<CIPr
W'b`6=@6oFl:]gqH*!#2:E2UN*4*#8KTnAGd\W)fI%$6LC?&@PnZ"6+oqB\ZBX<@seb,<#+H,(1`C8I8L?jh+-%'PcD6<K//$I<BJcQ+DAabA9C9e9=:
09J]3io`klJnWu5<_:1+]3J)c?I=qX\@%7#ZC9&@%@R:L:s-Y*0([^h]&`ge6NkC<2Oc_HL60>ha99fTl;GdWgJ1A".mTV4+IQKT-iQKfYomhG+inRDr
9WTGL)kg\Qa7W=MpN6R1#^bE%nJk@Aapb2)+o9GYj-icHtsuD#`f!Fa!G/&(Qs.jHDC4Z%0<Z$#me4AFc/b[R&PcX*a<d;M.t"EC1GUVAQB!A9S%=QKk
i`,=>tIIDj$g)*Vdb^(.:W>M&c3'qrkqEl-El%XUZTTkBYV![FKT;qDd90R1XM.r733R"2#[ik1[S8B'YDQNkKN1XL1NjIkRDq-iF@dDqIphtfS4Ct&b
g:M&`G'S<(f$G:So.&X:REG_gLh?2.g*.E3`3XT8!aa&+QAaf)l5Ft#b?3+Vs6ZJ4)kr<ra1m4GZSSG`cpuN<aJ,\+;?[^W-D?%e_^A@-!s+O<,A,4gW
s"aN=lbVQ<C4/7T3edT0Y0ZhUp(5_8&+t&A`lfYjNV,&h-$8n01\]V^3*NoUq1X*O:,';9Z@r)6-.ueA%V#Z9S=?b$H!18FEC('BnLqsCO=lF,Ki^S`B
1\AYVUXFX3L/"V+19"QRml':/Aj<)+W6MQMX5UlqVnUu-UZ5:Qh1%<1bo4>enS;Hl73WkShHH![k#LYo"?&?;\F[-nJ[Md>Q-08@!`s4ifffu>7Br1OL
lajCiZ_]1HjK)9+Pp=WsqnO/$LmI-X3S(2+BbRP'[AED@6lM"hI(dp3OD*lC&4DDhNm.[L5W;S8U=uY1a?:p/$e=f#>1Q[b,<(Y!s1iZ,Mt`_huJ9oQ:
*e0tEKc&#M*^=j;k6`ArT&nUbHb6b?T*,h5R`G5&Dl<C=FE;=Y/0@u%T!eX>SK-Kf3Y)<Tu]DK7qcfsQ3tem-8K(dkfq][ACn[9T+L(?d7YSZW4rTF/[
pR+SX]J?\X_ZffZP7RWIPWAKL[iS7lK48ZuGj;6F/qgplQ@P?g[m#d]nL-_f4;D[i;'7Gf5gf%fOY&iabn!AJ0m@!;%oPK5,QN_70`1!?9.[c$\;lCe=
Fo*d>D?@_m_&2mKC"Hb&)2R+E)t-6oK<H4UDhlVp[s=fbbhF.IW54m*h-N>F3AigZH&c52Lr0%lmn[9(5\JQJ\/:mF#i#`:E9B'j'+C+,G-LU9$hU=i)
o0L.AEh`5C!,"^b^Rnn]CV-Cm%_ZmQVYe'Z*O!LQcjR)bE#8e0lKl_7%sJ?_603n%i-?$;Z'HO>"70k/-m[PQQ1\(Er`)2MJ@J?$+JqSYU.XuoJ,dXKZ
EM"G.,GXeMKnHd@[#Dn\!n+*QFp!)Pu923@\&8#:?G`l!8HcR.Zbe[5?gKhL^&e/jXar#SsJSHO-@ZC$)V4At3e8p"eX]ge%80gsg$+hG,CKd$Uk:=La
o(mn,\3*leDk55/4c-2*%-]nl'7PRW:WjrWSsHJ3-_gfX9sl"[7jh:Pn*+0A9h5MS)de(pUi!1#AMGkL-rE_3L;E84;`>(psc[qX?-:m[i%`VK[qG&LI
.SA8[flF72*+F7_VcATO7(bqCWoC3(<UY?;bCglET*[2tlRItqXa#lR*(Tu+.-\Btp?ikn<Y);Pt6c6WZWQ:Z<]:GEc()r4n]&$1?$*D\"C4JbV<@2Y?
c,A6L@"2\c4RA,XS,F_Zo+FOPc+oXDg_*e/pW\o^a"Lcu0qeqNiABG`0</Qr]Vs1cAM/#?4@_KJ-m#7@UB(DJ/XM[G]O'@!QVWYAq!>ui?NgAr$L_ed^
P@;*WY@%m,&-.(a#lBK`<h:qCf:gh;S>07Nakc>pX;fXA:*;^**01K*;$sC(=Fh#Pc^Mq6VIhM7jF(@Xc2V>@H.,S$><EX)%"VG/[)KWlLbpVn.>A&5I
KtSZU=/fHPa,>?1Z[f=Rb#1Y7LUfE*^!FeQe!siX#Ompo*'f4%;&LA%B%7Yhr,mIj[mN]uDRJi]@Q/WfB&#/!$X%>X[^5g/S#3ia@1($[d)k0`t2QO5B
,6^E@C2cMFH.#G(GPnk]9]]lD<N%mB8=+0S_T-Zon[bjL;<B0(?-Yhg1_I*80<V0(p;@3\0+DKjQ$9GOVWe%l;F,Z;kuSk$&,iigaGI?$\VjegA`6]P4
\jFYdufm(tF8N/7DnWfh30lKD=JPWRjYmJJ3?E@0[,+DauAq)\pS38O_(NKD&,TZa&<=QZuA@q?nE`I@4TL3a`MRlrDqDpUn<h&$CJ5lq!]cuXj2TR]T
8%[Y(+D:g7fM[7:l\'5*[=N&r!naD\ff[%+2o,ZX(*AQZ]PE)D]0G#3FG$6:?o8FX2CGa(76Q4[F,#0$,HOg'8t$R9[H7Q'1Xg=#c-%Ep^QSmm5A,m=b
g8_pVs>0/JkX;).6?9[ML%@%iM<:i8[Me1'.d$IEro:uJUgKX*%fcH.N^a]:.Mro7YMa8':R<![/-?Rh*R2/MG'&bg<s;n$SYA1\f2j&asB;a$6BN1_h
3*E:.HZC0^"itEC4[Y&$h6Ql(DEr-TtM*i2/\Oqp&B"$u<B`hgOkanFEZnB(A(VAm%/-KNJK=O_pgt!7^,[D^r8K>!?(rCQm7&n!I!(q<[%&b!iI1el\
:t2O%B8qjf,D,5't1`5id39nDWu^RU]e;J!JP@VQG!Q?1b*]Qj<9R%0/fisADjI;Aap\YE#LPA80#F,0"^qP?[M;stu<\`<,)*>0[pG0!+Z5=*b&/1hq
@4G,4N/od:Q3.B%%-Gqhuk\U`mA+&>MgSP57FKag0c(1.t_ZJ#k)oH13KGPJHa!5JkPGW(V/#Pfn=dQ/uCme\=%61d>qdWIknCXEho2-^`-$i\09q\&Y
V@3B>h#VH)fUtSHF`D?J6Z+W;e##dG4hKpa#08OdCFkYKZ[;*O&#'&T[^P=AY?n,%@uo*Ml,J-042]fdE$hYhY-OX_Ecs@cn@:CX&UkkP,:&.n9!iipa
XQnM!!.8Gm0l5.1=qJu;/h5s_0j.D;<:P7Bfc=1R:+GHYs7Vjp4h$!%hRb_2C,rQ*G1Y-q\:>VDBPC;WtcgmUE=>mL:>cPL3khl&S@sb41r*2#9p8ZV*
GmbnTl)r)iB4gY-j$NS<@0aW3>\C6cF%f0$nCLZs4jpG_^*FfSR]S_s?ZiK.I[D@lE.S>l/T92(BB;#%QNC+:BUS*D`T)%49g`<_IJpKsOXOWi]=n95C
(0H%*u!gdqLfE&Hj:98"!\G%ZS^eoP\+[+\I1"d+NgKPI,Me>XMj_n)8`(HO["^bBD7["?U%_rGGc8%=;852+c!@T'U$Vohj@0/`!GE[%a9]P3]#*Vp/
9/7,Ik9!TA-(62mpPAqmg'f':kP14;9paY%.nu\P;j*ogiL8oG$;n$#SC\)G%4')VCodbW'A#>8\+:^dAr9EhH8$B7<1>[]+pWq^Wc?h,9Ksq.WJ;S*q
qPQSl]am:,DX_%K2,(O562dj8969G;Dl`,?Wj`WGLV^n_0fDi$kf5d<XD,@R`V_.SN8X?87iZ38D5#VMe/X1jeUR6\C8f0TbI/<_foR[ij9GQ6RUX"a5
\A.E+ht%J/NO]CH`H.^6W>i9LaQBW@5p_J=g,:b29g7q3<\Qqf1R'*2r0h;hP!)PXI_L-CTI8d_.4n%S6WBVY$Ct7:HXZ0;88nO1X<]4?n;A=M)/q7X`
jfR8fb^!.&`@o$46rT;7Rt.4"d&^qBTVOh<KR7346>oB9!/kZWBYVpU[K]X^-&,A*Xr>Liu'WbSRXGG)a=-@bBP>)'VW(PW&--JN<\gE!J?JNnHeC!MO
N0Aj#,2m&OF_UYAjJFd)A*s.E`m>Q$iiig.*]OmAJ^g$,"pAh]dcH$Nlm7t`iCmF7j#YN&V`k7nREI'&]mCo;%JVL[IQ*lVX$64FF48]pOq5P!!b\^t^
92V:_(HfU4\L='n,i+AGJ\$uaZ\RNLSgktJ]p?fBokJ7"Cb,4<LP,>%;$$+!2l__s)q1sD^W'7eA(!Y[m(uIp1@6&'`nVs%4rp0=JRM?0,Uc0ni0Z31Q
!<]ALf+W_LlSB9T.rfhnC]"k<IkT@Q)<Wb`)U?ChpVg<A_mk)#9;KRj^pPA.giSYB((k_%PkqA]=8dCpYHcB4GBFnIXjQg1=22s>l`.e%98h*()pV;#'
hZZ6]+LaOW8FJ.59Fg[`\.;?hB95PBkmn#YYG"[[Q7$(]38mA<BY*e8W]3)I2:b0#h=(7)>a?kkH`19S1ZfM(Pg'1(c\^)R&%\>'rE`u8be%0rPSuQF_
?m:\Z4uUdWdP/GN?NYMkTGho#YK,&"^T9DZea*=N?%=@!&<c@WE>+"!'YUBqrS<IAIU[rop)Zd<ggrf0/OH>/0K-2iZjmbh,KH7.-NsdiR*9.W.%J0B4
msd''mLfRDLpjl]h&\qWGsVGj^R>V&'aceH`'Dil7A\:b=;UqRpLhb9VIC9+MgXFTA>FQA0GC9rY0\Q<W#<MP]loac`,'gTiUVjJ]_asmO4SkIn.4#(k
3gN'EKFihD0qmSC%^1NiUeYT'-fX^5j#nJq5LIO];iI,fm_qu36Ib`1ThjHRpak@a0GZUa]Nour0dbaQP\9JGZ8QNF_J2&2F_lo5">QjZ+ET8/E()sk:
1/IK08CoI4-go7<\@&FlD-N%oT+TOc&,hjEK)aaT,M[B$k,@FN<P+LJb'._64*D"rGn`&JEOm\jpGB-YS1HUI/FQg6CNXU/MtCbMmk3#@&FX(07<+gE.
i:9`j!,)F9h%NU4,`/o13u]iJuDhsCj)fah25+3mnCC7mIiZmTEa.r3qd4DLip=IGKghS"/5h1Ibt^]m,MDh#]&tWl,^U$&pr7M?)n9XNUC=bgL2AJMO
A!p_bUeJkf$+<AaZL89Jh,Mcl$A\4h^!3+tfT7%dp5ObE8:cg_@p&3;16qhdMKcgpTW.]IRl(_0;WA2:CeOTCs:fMc4W3#iS9raGlR"Z?&IKZe5ojkI)
\mEVZ3n2?t;1a;K28elT!lL+YF:@A)?B?b1GCl-^XaWP&9\PKKosG:NEBWH*A:4_)!bLJQLQN>#?I%)\4gGS@N//_%BQd6,/5Y)8Zp[I*]^D.JXq_+D1
^:n>^>B+;DWG?Y/$h;oJYA1P8[,:h\[HsgS^nIu5pcC%H=`s]PP\j^hLA-<W8p:*nMH3(53=E&Lkj5=k5W,[UcHZ;hfrcnA+kQr_mc_l#u)b;W0i-*J`
21Pr?"ptJ'^^(ISY1;j8IP?^dhE,/Ms"F?LE:4j*]>N$Hd*362[#SWg%VFhP:6L7BqbH4U_k`5i]MC'u2P_*:iYp>6m?YV=l'i3f=5%;fVKZ#!*R(rXf
uX_0J!Xi3OD2>EEhm#s+Vg<:G@\!J[=+5*L\kVte`k\9G<iJlV.Jh/e82;h29?c`*$?!T$r_m$PP3LW,XFf^WC81(\?cWS*bqfqDj`B$U>7rD7GJp7N4
0bk#gN`iFQ^0dra+a4ro^X[M<earcr,<><>/N=ErR[$Ei*8"STe@]%s[UpVGGD>">Np+l0DY[WFseI2:#hCXg+INrC==bQEr8I:YK:AFJn'M"$9[N5E,
=';6@O*8I9\/K[@ZGCZ5f<G8+gM%+]K\=M05`DfBDJrfV.J239m6R<RQN`g\hIDUf0J!O3MZ%@+cg>c]a`rt"B-M0U$7V\-pbA`2DDalI[(H9TXLB@#D
6MQj*=qN7k4D8'$De6W6C!]lSQ+&%S'%lTp#&?SZ6k-(EVnb#]Mo]"tr2fJ]N]Ede(A8P3..`1Im]u#Eq%'/"S>rCi"Pf?;D9V!h]KX89d6Sn>U:K)h)
pae$%W/3%%H"hl#;*ZM7WP^[se-M<p?Jo[K\?3SCrZQko8?7Zn%C3eoPU3Z<HLHTtWKsbrA1;l.KmSh`h=0Sp3"i,T=jt2_m#'3#Y26cX[8:A.>ap".9
hZn:._WdF5"F`I=`)MBcbG1]M'GK&H20m;'5hasZKFUpYdX_h_DZ'^02qsh=RBZU.fl*KW[>q[MeK\3>o6]NF,-^-]-'ZGC6tb>LMG;^``^i:!Se1Y4^
,%KjtJ<D\Q`Y!<5q`M7UDi6'eq+teU?f.LGmPCfeKP-O2eD$hOG,20,bJ?p8Mm?)0e5r?D!_3$nMhTD<s=_gO_]W">'PM;27a6_\G$U<Fn`FesXKA\&o
7=9@4;33a5W()reEsKoo>/2*!P/9i:;rSB@1Vq5'_-#&m`_D[8^C,Yf*+0,Z_<$tBXt9O'#hc8B=HWt0SuJCj/M7?0NNHqQJqc$a^.J2$K!I53dsU=uf
'IW.a/Y4kFmKoW4ngWFP%+ah.HV:nCZE)Z(+g-?E4,I,3C0B?aj%em/`q!!g.o@t>!H9uHk]sl"3f&#F-=HEi!Z)shI#Kqc.$5r+t6F.a9[PORHZ88-d
at6i_FmF.IQD?T3:H#XtV>c-OA3Xk6@?a&.oOC6k=Q*/gLHdYUN&t^4@iZpjTY6AeEAm(8$F-bKPq0&K3(>QePP:+"kW-:FEd?_TM8smXG?Bc165j5ND
Ae-E-S3LDmgn'lPkJo1cfLal%CG0FbLd9[Wl<EXkaN+-IZ>buZ"A#Bi;N5cG_%6mkBn`++CC2)d4l\P#YeeSE&&fZ22Ca-'/FuunjJ6]RSXc]a9W#O@8
c_FlEA1AGUMmHPBj\Sl,I&dH.6<`RC5L[2MWpZ=LDl`+Zlng6"XAX28B@@&al%6DbtebZZG\Qc\,o,6mE<kdrJ`8D01@BlV)<)=^jh(#c!bY`kM>QG+2
<<a:3hdP$ZlE9t+kdm0.BM0R?0R0+<2TNV<9O4Nc:<G,0[7DN(@FBqAJ7HZ?5fG0phTGA=U2H^J1IlY8!UKO>E+&\&n7\fT>3kH,HsT6:)0CKGY;.S[k
M.@(6WdJ.ckM)<I1*,(ek9?IlsXtn->LpjI_ffqEUp4&]7e^_k!ZGN'oh$2.#i8NC8^-c^T=,?eMEP?3ffcnK7&#.7:d.fhp7ec>].*1Xb[_"<bM&1o/
fr_bqX^Q;/J+<$YakQ[cE?In[_!UuTd^hL,F-7X<M&ABd50<YsEFh8hjudTJNXmoU7*.&sA\F*//GHr+]uuff/(dR-M.nkc$#J"5KE7$#3D]aOiJPT^"
`81>L9-V\>b$jVB?PGVNTFKkDPam#[`3#sKLV`uqX.B:\7tM$^"jZ5m5E,i'!Bb_e!Wl8(TqYVHj]\Dgj$32Zn19I6n;'u96Q/?:3<S+*=A2]P;TY2<7
*t>+V]tW>GZMX#9lVpV,jm\WV8i"KAbjS/tQ(W0.nagcT^4AN"rH6@bsh"hAld5(-p!m`-QJ)6,F5KCnL#k(gd!sc`H2K%9dqC>i'7R/[lk>pB8q2fc@
ZaNZ/Y6Qd?!bhfP`(j=$mAB?!.#Vg%"H0mU4ok[HaVXnpAUKjaAX+`^9[GA`3(.U`Ys:g<<_lp)_mN#a:bY8.=/$?f4FeW]K@f?<p-i`2tE-7*g<h;JX
e`_Z"./8':(&Bi7>-"m0&AkCa:N9gq)#3QD4NB8fI3Dj$;Hu`V*@o2+.Ol^1;G?-=lG@AFL]7a,7T^5'HSm[_-V`C:+(C#i-NSGR)h?iREP<]CR-NZk&
Fh^7tmo4<iCR0A=UXtm*I!&.thTK`%5rh`*l0`q\$$$9s1cO;!8XEYG#c*L3l2k<].+QJW'\i5rmRI-')e[\'GO>mq>^f$G_oUZD@=lC6DHn]o#JW39O
7V6N4b&`Nj<G5>eS_G[h'*,N!W@Z=XY6doa`]EgMCI7S"#L5f+;Gk]jd?&OkJs-u0m(j%]i6qQE$Sc[Js/iIHlj?+63$H?c>aCWePt0RHo.bX_:eA\\E
DjL-5iDcF53fjd-pY4kTLbu<YW^jV]DZ.5GOg[<n=()6=]M;-NF]:cAl,Z"60K2qYf/M$rd2t5/G0*0*,pbi'3`-cDL])D=CJC#'g(WBImXU@H&u807=
6Ob5I#DOZ?j6BWgqsO:@Nm<=jq3B+an_%tIXhMZ7UDa.T_-O&$!sL0M6DJ!Qq@G4U$6OdU"D*hN)mi;b"\^b+m'oWZAj]l%%LAAN#-*qb!ho8Jks3]A?
1d$2?cTCYt9TMg`:H*QMtba:s7.'CAZ4IN<+c;a**m=aPF^bI0D`P;M?7+Sbd[&$2*b&E,-aMTSW?'I9(mdSlf0"JH2/m`P#?-sY]?G#`WN@fXC3FNJj
IK(LV="dW!>n]3*M+->,IqUM"f,e^0+S<]<hSA:8_d\P6Tc6qUl*5Ui8,*ebO-98Ds,X?j^3KWikN;_b]/km-Md4%qT*)5ZZ8mK&][g(lM\cW=8eqjl:
G-^[AE&fD7Xg,6;=98ubO(HQDRA0a+!?GM(Y+7!Ph?r>)"S;Si#]R6a0"?dRDpX_<d,CPIeTA,qN*dJZ!f&Y;4L0`qO"l/8u[15l_?CW?b^jVo''$Nr:
.6dc]>E5ro*%>\X8"mjJdlk'B=(+r$i/XmJ=6Cna`BFSU2^Q7#d+HCSo!$(N77Y96@D3)d^DC-F<Y$a0%K8)rCNsXUfb.Z]]5/`>ebTOi)f\EdhCB9hR
BLEjdXeaOPiW:2X3<*?KCAdf>3$=Te?/3d&us3j]bo<4s2D!0K:t;0*FR-J"M-Q<1<#+n'GVUPhC[qLb3`4OE;;QSc7-IXJbd3Zns'XbmBF=_8M<a)h+
[NYa"h+0[`p%!7dn*/;37c#!Z0H>Te]6b^e[Nmp>0C-f'2CfOLgqJae'%Am>niaH$?[fJC`.YJs6+emm/ac6%"FqK-8*oIp><pnjsK)sO6C%lRi?1!^J
c5K.JK;phr=tc^@ihjsmrO?`N!]aRib[*C%Mj&O=O'E$t3&9$LpOOF[<SG-sH5nqDe%T>?"gE0KXLe<MUUece]9,pgHQ"Ol_['8M+?S\Zb9q"?P>0']j
>Rr&-sA='P&V5\bY2_&Ttt-=l#1-L=jc7TjDsp_H9$W%Omh;Dk[;V4h8',YWHg58ZnQ[Yj;X:EJ\a3(QCu^j+su&YYABjf%Tt4TST0qZI&rarQmuWeBI
"H^K"4-@Frh!nR0#8#E<\0);%O0CM^*RM$"RU&DD'&d4)i%L;$="5jcBm\#I)%)Krh!tl:e>8a;X9l/&9K%TgDVc2W6_O+P%Eq]`oMLc)r`BgR2/RI-]
_g%L,tdFc7]hQN5+.cEjdRO77o+M/"T5b$$T@m*J0Q+(]IGYlsLI25ZYWo$M6O`(H9,@-aaj=0pJO-I!$p:7jDF3-Id#bq,l]81JLZS#E12mBDtJ/[4S
!;28gPf)_YR7d+\Oa@&6jN9R.9[!CDChVWtr%ElNm=@B[hDA2;iWrUb_:Kpl#1MOITl*-pbaX;rlMeWL;D2)6+!?e8E_hQjLkA$JoBO2\G^=d+^ZF[Cb
?=4!X<IQBWaYec7B8?X!,F=>\9q0^mFc,cGo#"h')N84`G%e*In?6DpUUa+B[`3uRU[.U&:sL)@SEl$a.JC&GlP6I=NP("ZOVQ'?.D9T)dCQg?#qfMA(
XKOnOBGE\3FZ4Ka)XJ$drjiseck,s<Xr_ViG-G.X,&4##DqFML^]N\=t`[T;m$5@&ZGa^Cs>`Nd(+?i",S2<#_G_n<9IsDX5ONKJ1M^Ao>6=bZG6iM0`
8mP9Suh1?_1j=Ki>ibU4Fbe+>[;Q4hc/U)u4n:?[\hTn^[\,JPOj<]u(P<g2[I$fo0>ca>>>>n/<GSU4iJ,L,9A.LC)2DQ,un&,tK9_`&P/V!(^YPHlI
rD7FL00isG99?s_((ic#-%#:j&U&*R5bN$jRiC9q.]A>Z5S&7YH_E%2U/;mI/($-CL;!80X0cA":-Yh:WIU`:I>H26IaYomU9?]O[A27`D&H3+QD<h4S
IU))d@N$7he8</0ronHp'qY&)tikg5.FLb`C]E'nQ"JKn.iBZY(&u<m&"(u!!KO!X7p,mkRcj;5ulN7L@/V1;:GR3MNGRj4:qkc[-RlrAgY+TN%489AK
VMh2C$kNT/$pc2s(T?dA#C;M_Pc&?)YN8p<^B)3d'#ln#eI?Kg_(ORM9S9ZlC=a%8ZA8]UG+ZS8E3sWJ=5D4[>o$7:mnJejASI_Y\t8G'2#,%TNfJ0mj
ut=;`p=ZUP1X\d$h<PkKW=S(p@KmI#rsu45\DN.7M6,mi"8[5]HUC=;;;WZ/Z?F+CWR.LMoS%'AUet&r9]UMMT&m*VujVA/gN[(aN">Fgm;nMdWJ4H]r
t7nOLGp6%X8s(\;'Mn2\GB8I/*e]-gX=ON$(PTb5q:JB?tc'8Z)eoW5EDTQouV#rMgDH/IDuDc=mA?#YsOB`I$I5&/'I[2#mdKMBr,6,XqWKKT6@48GH
>\2?m8P@@G^N=?n<ZJX@,?CR80KrgR1;:h:,I%`mhfbnd,k]S-h'41b*Y=B:R+h82*!4Tta`D1DoaeL0.o&uZmj_CdOk(b(q98_7m/MD/!c4]p!K`gPK
u.:Z'S4=*suZ,CX%HIRIbZ2@$uia"^$;f4bh"E+N`pKWIHfi7+2q.s4WRi:6d9QN%p_r$E7ANHO)*$0T>gLQ7aLSd(VW7Nd;R1\lm&cel?,KXWm##)(W
)$kQD%2hVmZQ1(lX/^^Ci]u+XTN^nq_rH@*Qn4@R[PT+DjX`VY;g1N_UNIf3A6n(&+\Y!4r\u`u%LFi/>[XQUSTQ(hDb0#-ChqE^Jq"p"J`5Aa":L)YO
G@Y\s!bOp3fU2u9%'kpIgrQP]_q:iO?B.!IWKUj*!(_mJ,S,BFh-pX.hI,#.$U%^#MZC*COYA`K6;*G2Ro`N/_&+.70]JuiU.%QQf-J)2Pkjs#NH&TAZ
@d!`jcje)u#HEYXNF9<LacQgY%):Nn-c\@*lB/ZSQ!R=REpA*n3^)P.\8_Vp%?H6^KNUOcThkm%>Dk<]S\1YXa"?!7:7=nQ2)/'g!tlC]VKPVBi>e@2:
nJ]!.8,i,&FdGX.1n%;+P*HtAp-TRhZ9Lp`((@FWXY0TLe`HUt,Xa-&COn-#6$)c%a(3LWse1f[d4!T7^dcR.gR$3s`J@7,,3nIXt^iu;$:D(Ypcke^u
q(m:/EjsJPO_2YG,D[]0.@dPQ:Tf3qE;Lpb'B)9k2Ek\AE@ist^\i..fKeBXLV'N==2&.a0\S$Cc>CV:5Kg_oK"HYU?9l7>?)T(LRmCqU8['&Cb9=jt"
!?-CTY3Y&<'0tbl3F5LRWVJl?FP\U@=i1G:0E'4CQLCbLW-mp]X9uml<bS)Wo-^j?[s1!hEH($*c</#AXV/._[Xf,%[+ii>Ck[C[eF1i)\*4MGpBk%(B
0Tb>EqB_7+%dWb/%o2*f,0L&UVbC2I9kH(O/mKD'jV'^X7PlDX?.lR\Mb(-=/.V)B*V:Bm)@:4Y<GY2)`&s=[(hhiM$aQFMHFD$c;.^:$ZkC1+-VdX,@
k#jGVIUI6te&@'fS7'CD1s_hO`0JBF-B-1Z7$2Kl^I<ed)9DoM*4(EZp=)hM_b#S&W@l7_dIac^m7Jna]+2fPL2#iND57gOiqp(4Vd@kTM?j"'$rF:6g
$_ljaW0#?:d+/75T:ll_d\0uX>E"Y"(pZOMB_,bqeHL-QC;7.bBaOHJV'dggXFc:ju<OlSU^ZW:e.=ANj#(.-]u`&`+$3B]Fm>^2_q;Wr[+i$iU=rQ1J
n[?">TZ"gSh$'A"!Jd7f@?2f\8ZfrkUdXTmk]QrJ*f%PqQ/T'uC0i/5u#gT<hkIoc$M>W\g9q@@9pie"[QFL:TB*.6!*Fjpr+AB09b&5:@b"<'OX,8!-
43h+t>b-k(*&_u[Huu/OFB;%"EBH[L-@P6_nl%T'O8ruHZ^BbHT`7PHBnu)qFu)5T3_\8u+r+*9-R*@.>C6s&9G.9J.[Su#Me]k-;5f><.s!.;Q5*PdN
a@1tLETC*b1`W(b8iOckf1ic.:aco6c+gS7r^F57`0JAe,>)9U8Q1uZ\RN>pRagnge:hrQ@gRTd%do`qi5^e#sjF@!;#isJ\6?@KN/:ATcMaGW1s,#oe
oTX+X6TorKmO3I$d43=npnRli.nb9:rAk6*3/3X7L=2NY`IWXSRuSl$";Can5C<q[R*9fJ1b_)i4ZYS<<V%5L6e#jpnG7fSrWY;+mHIDaqs^)!Ju:h`^
<:nk<B7^4^*N3b#*r8LJK@7_/nB-fd^FniS"BCsBddDj5(L&\EgAQqbhblRh'YKt)E,7[JGc/hmCBERlgaUFi.P@9fX\Z=3OB\-tkI9m^M)?+Lcef-/'
X"TsKu.EZ6Y2aX?;>nSI&>QJcHjjq<2b"<[-=GI:c<G,#qC,pjoGXuYF`0<dX:"sY.]S]O-mWI08BY%X9Y[L0P_tESpPmAMgWCYB88IQuM/]]qeQDcf;
i&IXaY&s,+SG1XhhXck<_OE,0V%Q^XFCnqEIFq>hiPkL1k8<)"P9PYLU+0Sc7Lla+i?AW(GOI`h:Yrc(%XSH<N:%4/K*Uo??P!.b#W3ooULapZirch&c
n1Xb3F*Yhd0m37[(<26fE4ED+;^ZC5=TiE8.dP<]iMDY)n@0EgWk**ZW&u9TMtPVDV_L(FfkF6RLN0J$%q_r7#;.4PT&`tQ>9EV\!PQs02AMr6rYM6ZB
u??_&7HR7]M?j/1s.MFT'^/3S-"A4UX5tjJDbuo6[Ac1d][%GXUdF,QFE$YkQ7&cZJ5R%7H![K/_+8*A%53DP>4'7d_d(Yhm6j<&%@.-5U5[PjS,_1(I
57/"mG:bVL'G<(Nc.bobV^LJ[(\XhA?hjoenRDjEC:$Y4t.96=[+0KT8>9[\6tP)TSXdtSCGD&VM3o9NrAB9_`1*9LFn]pHin,H^M'I1XaF`M3/p._<+
rN1Di6:#!@.r*Yt4&^SpXLl6?Md,7=(8BriDQ.(B@MR&W_YP-UX"_SX*WjA(hY5(XeT<L5OS'W#e'Zad#%X"I@+(h1@<r1k(ENkQlL0MY%Enl=CbB8nd
@V2bV]f6s%j^;$E\/+=^ooXjF&0X"L9(Zf:IQ"H+NoTAG*A[-4@'@?1\C-PpNYga:$*'5dVEL]mQ-ZK4N=@ehFVY0G"l\BU\M!mdC^9"DgJ8'FK5b3"c
SOst`M2fm4C8`ePV$#^JJs[-/=T*%C^7Qshs]#7@ctWp?b#MBAaHhQ#t;%aIRjk>?6sIe0qj,WgYcMR*%/qbBs!&0+;%]WE!P8%'draNpA/cn*$WE%`1
r^T)7/<'=;>1*Bgnq-af@C]+(kL;=[+r"mRY38lFIqoLuHq+k,2KQdnq(YIl"l=p3^&hB$Aau'aHAgK&,(<n%$WRqsb/tO)?E/^cL%&FP=jCj_&#\^dl
858.u7g"`r[:M3`eII`3.>4.D;W:T!11@s[WafH2"*]e+3^*`g5]e/U^gR,eMo&dS<pOrX($L8:rGGi5j0K?TQq`J=%j36$9V^jRXe?H/0'>dbhW=VDY
:4&Cl+.%H/1aLGYGeJP3+f2b2a;A&&m=%._7HkS3`]foon:q9+U*3tObG_s>D,U,:?3&lSjh<fro0%gOf]7/oH'0(`U>1WEXAf:R_D6tn;s3+Wf1AJF1
hH4%`;RgQ<Ja+oth5&+%73D*DG3VNs,/'7ZGZJ>l\&`M%Eu]UlG40n_&+MSuoM,&I?$-m*E1^`MJ,r?HItA4*s!8-[k@jfra:2>*&^AJ;Pd]:DCZ;]<Z
`5.g]J/KCd6Ns5,0@XuVYY\n7%/r-ODI[CMDIlknj.QYW>@M&.b.2KQiea/&aRdDd3t$\9bXIRQ'WYA*')[uVPpNHAJHnrl_Z\&nV;Eq[3'Q,+LnCm[c
jm-ZH$r]9[Z('9?h's2<OnW_Um0+#q=FiUgaW+aOf<M/\/MF\=&]ORAf3Oe%V3'.VU$Xe.)V'1_VM/-2QEm,=\+Y3]3+`AjeN6SsH]UM$hSsT1._i:j4
pW\,gd\M,p<.n_tjao\7pQ)%eS1?[VUcP;(Ci%\@k,J#`=V''27r=-KouPE=RE(GH@gpF@=p]X333_OR=ErUA^ZHZoLsl<m"g(KgP;+JUa*fJ4DfHiQ/
s*AhRd%Ek8+a@#);/[?gu$b"ngV,?C7+b:1;M3?jI\R)N%.\qOq1n-$SFI@23fd(k`"Pi!"Sk@qMDRl9Rk#"o=G2GE/q;hE;5'q;I(FdqSlr!P)pa8a]
r%Id!$Fj(_3O]AT0/jOTe&,&;+d/.fme$bg!HPW&W'W#CgbH*mBXZ09A2$JDXF912_e:[1a9@ekUuTU`4,/'^8ZK*)Up2/;LIXM@2lHIr,DX(@4Mq&1!
#n+Iq>BW@093s2lQ2Tk9+SSE_p<\7\U-j3HGi1WP3:.t*'k<pT/WhGU1\*e*pIsW&\6s)(s'I?r&XlOq9(-M*,"4prr0\2j7!$F5Q:Y3r8[8Gk<JtF?i
KTis6CbVs0)Itqu7])jc>Ip4F;gNEDX:1j7gLsG'I$JPY]/6HB<:;J,5X2Ns:L;]V8LhXp7RD<F$GiC8f#uFjF'DSW?j7UP_\mLGlHo<;BW_p67IS'tf
,tQbb"''Ko&fZKi,!Jg'0sC0I4g\Ja58O]3`kL9\;)-5CU61_./\M$'ugjkSg4W0K[cfX5"hl-r!`U&T*'DX3HYp3p&;U?f<]8-+/RS+sct;45P;@VbW
Kd37o@]mF;DR?c@(+=0/8ffOC!53ZjQda%q`K!8+tYZh$VC&tGkPlg$@*&&UW_'j)5Dm3Wd?N0ldnaRPBWIAb=a$>E`?Tp^"Hlkm1W"<]-4,i3[o8\C7
qHj<Q8]#C49+582&r@oj&]RI2OSkpu4&bG$^%V]e!lTY6CH+;<YpR4d.[l./:Y#XN$[+3->/FpgKb>"4aiT=F[\#JAK^\-Ik>'p)Y[j/cNp^n/N!."\F
cuqg-R$&a+GDp393R,&`qOF\72)dbJf:,7\^\&DlSO=YePG-g"\p'f1ZHr.L*Ou.D'R>5)B1>%h7L]@ReBaOO07d]$+Nt:#rqOKkTFd$Kf&^p!TnY\:7
Ook8S7IfDAg*FjVg%+Pf0n.n%\rNc)r1N;ej,]Q5QPW7])#qDgBCe=)s--G[!cBd+[&HJY?_(mLUDjkda/7Vo8`!IZ0&.\h:!458hqaN";t7kH1%RGU>
c%Aumtf'bZiq]QV6#/Dp9*98a57__hiHQ7T/q`3Gq6IF-k->(hip^0rBFgCF^7l'6P,%^*=ulhpkO[qP]/HpB(eX,7kgd(s695hD174e%Q@oZ#mj=AR;
SiGAOlX73-UG5JW3:i:ADrEes,`T735^_9Rhi]+[O1tW%YCO'g/H[&qdl@>Sjec]R^P5/oJn`L1.>nuZ9"^0=$*+o8>QG]<pUi,YM+;@UPDCZa:Q&aAc
#U-"Wi"dR&_-G;i\27eYE/Pf/EP1)a?q8YSCpGAHPRbK5r(*EY%%lM-UJ<t]j#;U+"pQOU[aMUKOR\n<8?BI8@5)R7]`u"V1Qa)L9U6G@8<*E[5eSk)V
p=r(^E<6(E8V6*_.RLMGfgpaCPXYhpJ/7uNT)i\hR@V(J4Xol=9Jsf5_iB`*6cuMkRDR4k/nV8:c/JaK7$co:*QY(Q?lXln$e;Qq02n0MI&+=j3ZB!LN
?d[Ns)WXUfe7p\bjhR:1#rT47[Z^Fqg09R"nk!hc$d):h4*K&7c8o@!QuPSklf1&lF#.m097%Z;1Esf)LmnGRuni.NR-l<eR@qK<I:/FA5YZOa(QQ$`Q
FVos2IIk3J=2AfIE-Y*d?N>^XtJ\`QL&ea>,k)L0fSmd;YW!fj3ShW;#EU3qI)>e]*u]^;<pa.^pB<:N[7?k""H`EB.`2CeERiC8#Y\^P((&[kD=@*-`
!2C&NJ@\\TXNdpI8CtIK<-BbFCPN)oX.%0Vj5EN1T>hK9Z9cSC`G-C8-4@*4SWQ\Jjo.Dk<4-LWYU4B(#9t-J('DkWDTC^H:qIY*"aCZcgcCZ>m#V[a8
`7Om(9C[PPK*o\+b#ItgPNB/<bUt,Q*n+cmHDpuS'&G"+*2iHnLh?FRRouc<qOJ!(D0d=kMgY@)nr_aQq?8:)?,Uh%>gh?1q&Gl2i]r]Kd=1QRF&$5W\
]ka(YO8PPB^)PbZJeAKn?T9F37Di\>Tb.jrC4n(eN8>OlCX`&4jet:]k4WaYDR\&A4GZ&So<$b)%fS)n>?Z/pZ$1$e?MNk2sKi1q<;Kkr9a'1+2<<slK
BmN*Y$;*UMo.1L*tlq%no3dg@tslC_u1[T8ucUe?Z,/9RBA+5"tiFGTN`;8U)/NT-`GC9Ku=i<LA49X=m8^9Z"PukuUH$)5^bJX4]1Y`BjjfO\YHM.sI
9I<Q#?@DKMZM9!\O[$*?2tI^]`Y"E`7M97o8Zk5::[s$WuJ#'RM#cN9f"QY,j0Y/*hFG`X(MD8[@e.\=cT+T*kQecjK/'pB)R4+W&A#iu-`&6g618PjM
)]1ES-]3b]uQf!Ng9)+"amhXe60jY"6khObQm2;B>Vg%A4d?u$3^YeJtNBO34HhZuY`]BIJ]RY!!0dU=;h"snb3tg9MZ50O8>XJZV=tIB`p"mIP&.eNu
_#nM3]Llnp]f$igAn0u2=eD2_X%l?3GAlZ@I<;2t"CB&n18Ef"N%t-_TP+d2iY_8"X`<ZD;]b+E9/>n(G4>Via2uec@`"5g\"P`FBP?%^!YmY8aRT/6Z
NEP(c09i2cKu:$Fs<6T#)fQATQe:/H7>rZrA=GG%$SRcr"4BA9>g5WkOUNX"$^.gi@F^!1(B<&kGpH;$iGCCL4:hnCT@\.fH+U'2<t>.Us3``A7i^)"3
rc+F?G7"H6%R?l'8)sCY2U=\9WMa<\n!>Y4o'QW?;H[<,oF$iCo]03m@QamW*6VZeSXM.eiSm<_$Hqh/1Wg;HI+mL[jeJ2ttNA_4;ek5j!?XKm?E*8Fn
Mm:1)Xd;#L=qOpp8"'''
	exec(zlib.decompress(base64.a85decode(_SRC_B85)).decode("utf-8"), multiCMD.__dict__)

version = '1.67'
VERSION = version
__version__ = version
COMMIT_DATE = '2026-11-25'

# The sbin directories a non-root PATH often omits: smartmontools installs smartctl there (e.g. Debian), yet `--sudo`
# exists exactly for non-root users who want SMART; and macOS keeps diskutil in /usr/sbin and mount in /sbin, where
# cron's PATH (/usr/bin:/bin) does not look.
SBIN_DIRS = ["/usr/sbin", "/sbin", "/usr/local/sbin", "/opt/homebrew/sbin"]

def find_command(name, fallback_dirs=SBIN_DIRS):
	return shutil.which(name) or shutil.which(name, path=os.pathsep.join(fallback_dirs))

SMARTCTL_PATH = find_command("smartctl")
# Not found: run by name, so multiCMD answers 127 (statblk's note names the command on stderr).
DISKUTIL_PATH = find_command("diskutil") or "diskutil"
MOUNT_PATH = find_command("mount") or "mount"
IS_DARWIN = (sys.platform == "darwin")
MOUNTINFO_PATH = '/proc/self/mountinfo'
_DEBUG_MODE = False
LSBLK_PAIR_RE = re.compile(r'(\w+)="([^"]*)"')
# Output columns that come (at least partly) from the lsblk call on Linux.
LSBLK_FIELDS = {'SIZE', 'FSTYPE', 'UUID', 'LABEL', 'MODEL', 'SERIAL'}
# The columns the note below names (SIZE and LABEL have their own sysfs and /dev/disk sources).
LSBLK_NOTE_FIELDS = {'FSTYPE', 'UUID', 'MODEL', 'SERIAL'}
LSBLK_LACKS = "FSTYPE of an unmounted filesystem is blank (-F keeps it), and UUID, MODEL and SERIAL come from sysfs and /dev/disk instead and may be incomplete"
# multiCMD's return codes for a command it stopped at --timeout, and for one it did not find.
TIMEOUT_RETURNCODE = 124
NOT_FOUND_RETURNCODE = 127
NOT_FOUND_HINT = {'lsblk': ' (it comes with util-linux)'}
# What is missing when one of the commands statblk reads did not answer in full (see cut_note).
CUT_WHAT = {
	'diskutil': "an unmounted device may have no SIZE or FSTYPE, and UUID, LABEL, MODEL, SERIAL and DISCARD may be blank or N/A",
	'mount': "mounted filesystems may be missing, or listed with no MOUNTPOINT or FSUSE%",
	'lsblk': LSBLK_LACKS,
}
_OCTAL_ESCAPE_RE = re.compile(r'\\([0-7]{3})')
_HEX_ESCAPE_RE = re.compile(rb'\\x([0-9a-fA-F]{2})')

def debug_exc(context, exc):
	if _DEBUG_MODE:
		print(f"DEBUG [{context}]: {exc}", file=sys.stderr)
		traceback.print_exc()

def compile_filter_pattern(filter_patterns):
	"""Compile CLI filter patterns into one regex.

	>>> p = compile_filter_pattern(['sda', 'nvme'])
	>>> bool(p.search('sda1'))
	True
	>>> bool(p.search('hd0'))
	False
	"""
	try:
		return re.compile('|'.join(filter_patterns))
	except re.error as e:
		print(f"Invalid filter pattern: {e}", file=sys.stderr)
		sys.exit(1)

def _decode_proc_path(path):
	r"""Decode the octal escapes the kernel uses in /proc mount paths
	(space, tab, newline and backslash).

	>>> _decode_proc_path('/mnt\\040disk')
	'/mnt disk'
	>>> _decode_proc_path('/mnt/disk')
	'/mnt/disk'
	"""
	if '\\' not in path:
		return path
	return _OCTAL_ESCAPE_RE.sub(lambda m: chr(int(m.group(1), 8)), path)

def _decode_hex_escapes(text):
	r"""Decode \xNN byte escapes used by lsblk -P and udev symlink names.

	Escaped bytes are reassembled before UTF-8 decoding, so multi-byte
	characters escaped one byte at a time come back intact.

	>>> _decode_hex_escapes('my\\x20label')
	'my label'
	>>> _decode_hex_escapes('plain')
	'plain'
	"""
	if '\\x' not in text:
		return text
	raw = _HEX_ESCAPE_RE.sub(lambda m: bytes([int(m.group(1), 16)]), text.encode('utf-8'))
	return raw.decode('utf-8', errors='replace')

def parse_lsblk_pairs_line(line):
	"""Parse one lsblk -P output line into a {column: value} dict.

	>>> fields = parse_lsblk_pairs_line('NAME="/dev/sda" SIZE="107374182400" FSTYPE="ext4" UUID="abc-123" LABEL="boot"')
	>>> fields['NAME'], fields['SIZE'], fields['FSTYPE'], fields['UUID'], fields['LABEL']
	('/dev/sda', '107374182400', 'ext4', 'abc-123', 'boot')
	"""
	return {key: _decode_hex_escapes(value) for key, value in LSBLK_PAIR_RE.findall(line)}

def populate_lsblk_dicts(stdout, output_fields_set, uuid_dict, fstype_dict, label_dict, size_dict,
						model_dict=None, serial_dict=None):
	"""Populate device metadata dicts from lsblk -P stdout lines.

	MODEL/SERIAL come from udev via lsblk and are only set on whole disks.

	>>> u, f, l, s = {}, {}, {}, {}
	>>> populate_lsblk_dicts(
	...     ['NAME="/dev/sda" SIZE="100" FSTYPE="ext4" UUID="u1" LABEL="l1"'],
	...     {'SIZE', 'FSTYPE', 'UUID', 'LABEL'}, u, f, l, s)
	>>> s['/dev/sda'], f['/dev/sda'], u['/dev/sda'], l['/dev/sda']
	(100, 'ext4', 'u1', 'l1')
	"""
	for line in stdout:
		line = line.strip()
		if not line:
			continue
		try:
			fields = parse_lsblk_pairs_line(line)
			lsblk_name = fields.get('NAME', '')
			lsblk_size = fields.get('SIZE', '')
			lsblk_fstype = fields.get('FSTYPE', '')
			lsblk_uuid = fields.get('UUID', '')
			lsblk_label = fields.get('LABEL', '')
			if lsblk_name.startswith(os.path.sep):
				lsblk_name = os.path.realpath(lsblk_name)
			if 'UUID' in output_fields_set and lsblk_uuid:
				uuid_dict[lsblk_name] = lsblk_uuid
			if 'FSTYPE' in output_fields_set and lsblk_fstype:
				fstype_dict[lsblk_name] = lsblk_fstype
			if 'LABEL' in output_fields_set and lsblk_label:
				label_dict[lsblk_name] = lsblk_label
			if 'MODEL' in output_fields_set and model_dict is not None and fields.get('MODEL'):
				model_dict[lsblk_name] = " ".join(fields['MODEL'].split())
			if 'SERIAL' in output_fields_set and serial_dict is not None and fields.get('SERIAL'):
				serial_dict[lsblk_name] = " ".join(fields['SERIAL'].split())
			if 'SIZE' in output_fields_set:
				size_dict[lsblk_name] = int(lsblk_size)
		except Exception as e:
			debug_exc('lsblk line', e)

def read_text(path):
	try:
		with open(path, "r", encoding="utf-8", errors="ignore") as f:
			return f.read().strip()
	except Exception:
		return None

def read_int(path):
	s = read_text(path)
	if s is None:
		return 0
	try:
		return int(s)
	except Exception:
		return 0

def build_symlink_dict(dir_path):
	"""
	Build map: devname -> token (uuid or label string) using symlinks under
	/dev/disk/by-uuid or /dev/disk/by-label.
	"""
	mapping = {}
	if not os.path.isdir(dir_path):
		return mapping
	try:
		for entry in os.listdir(dir_path):
			p = os.path.join(dir_path, entry)
			try:
				if os.path.islink(p):
					tgt = os.path.realpath(p)
					mapping.setdefault(tgt, _decode_hex_escapes(entry))
			except Exception:
				continue
	except Exception:
		pass
	return mapping

def parse_bytes_from_diskutil_size(value):
	"""Byte count from a diskutil size line, or None when it gives none.

	>>> parse_bytes_from_diskutil_size('500.3 GB (500277792768 Bytes) (exactly 977105064 512-Byte-Units)')
	500277792768
	>>> parse_bytes_from_diskutil_size('0 B (0 Bytes) (exactly 0 512-Byte-Units)')
	0
	>>> parse_bytes_from_diskutil_size('') is None, parse_bytes_from_diskutil_size('no bytes here') is None
	(True, True)
	"""
	match = re.search(r"\((\d+)\s+Bytes\)", value or "")
	return int(match.group(1)) if match else None

def get_macos_diskutil_info(timeout=0, unanswered=None):
	"""
	Build map: /dev/diskXsY -> info from `diskutil info -all`.
	Only used on macOS. timeout: seconds without output before diskutil is stopped (0: no limit).
	unanswered: a dict that gets 'diskutil': its return code when it did not answer in full (124: the timeout stopped
	it; 127: not found; any other: it failed). What it printed is still read, but it may end in the middle of a device.
	"""
	if not IS_DARWIN:
		return {}
	info_map = {}
	task = multiCMD.run_command(f"{DISKUTIL_PATH} info -all", timeout=timeout, quiet=True, return_object=True, use_sudo=False)
	if task.returncode != 0 and unanswered is not None:
		unanswered['diskutil'] = task.returncode
	# Blank lines split one device's sections and lines of stars split devices: a device ends where the next one's
	# Device Node starts. "Not applicable (no file system)" and the like are no value, except an empty slot's size,
	# which is 0 as in 1.62 (a zero-size device, hidden by default).
	devices = []
	for line in task.stdout:
		if ":" not in line:
			continue
		key, value = (part.strip() for part in line.split(":", 1))
		if key == "Device Node":
			devices.append({})
		if devices:
			if not value.startswith("Not applicable"):
				devices[-1][key] = value
			elif key == "Disk Size" and "(no media)" in value:
				devices[-1][key] = "0 B (0 Bytes)"
	for current in devices:
		devnode = current.get("Device Node")
		if not devnode:
			continue
		# None: diskutil gave this device no size (0 is a size it gave). Disk Size first; Volume Total Space only when
		# there is no Disk Size (kept from 1.38 for an older macOS; macOS 26 prints no such line).
		size_bytes = None
		for size_key in ("Disk Size", "Volume Total Space"):
			value = parse_bytes_from_diskutil_size(current.get(size_key))
			if size_bytes is None:
				size_bytes = value
		model = current.get("Device / Media Name") or current.get("Media Name") or ""
		serial = current.get("Serial Number") or ""
		# Type (Bundle) is the word mount prints (apfs, msdos, exfat, hfs), so a mounted and an unmounted volume read
		# alike; File System Personality (APFS, MS-DOS FAT32) only where it is missing.
		fstype = current.get("Type (Bundle)") or current.get("File System Personality") or ""
		label = current.get("Volume Name") or ""
		uuid = (
			current.get("Volume UUID")
			or current.get("Disk / Partition UUID")
			or current.get("APFS Volume Disk (Role)")
			or ""
		)
		solid_state = (current.get("Solid State") or "").lower()
		if solid_state == "yes":
			discard = "Yes"
		elif solid_state == "no":
			discard = "No"
		else:
			discard = "N/A"
		info_map[devnode] = {
			"SIZE_BYTES": size_bytes,
			"FSTYPE": fstype,
			"UUID": uuid,
			"LABEL": label,
			"MODEL": model,
			"SERIAL": serial,
			"DISCARD": discard,
		}
	return info_map

# mountpoint -> the done lock of a thread still blocked in os.statvfs from an earlier call (held until it returns).
_HUNG_STATVFS = {}
# Floor on the statvfs wait, so healthy mounts still get answered after a stuck
# smartctl has used up the refresh deadline. Measured 2026-11-14 in Docker on a 32-core
# host at load 210 to 226: 120,000 healthy statvfs calls through _statvfs_with_timeout
# (thread start and wait included; /, tmpfs, /proc; Python 3.6, 3.11, 3.14) took
# p99.9 11 to 14 ms and at most 119 ms, so 0.5 s leaves 4x room over the slowest. Each
# mount first found hung after the deadline adds this much to that refresh (one already
# known to hang adds nothing). Network mounts add their round trip (not measured here).
STATVFS_MIN_WAIT = 0.5

def _statvfs_with_timeout(mountpoint, timeout):
	"""os.statvfs that gives up after `timeout` seconds (dead NFS/CIFS server).

	Returns None on timeout. The blocked thread can't be cancelled, so it is
	remembered and later calls for that mountpoint return None right away
	instead of piling up another stuck thread every watch refresh. An error
	os.statvfs answers with (EIO, a directory this user cannot search) is
	raised, in the caller's thread.

	The thread is started by one C call, _thread.start_new_thread, and waited for on a bare lock it releases, so
	the main thread takes no lock of threading's: a Ctrl-C that lands in threading.Thread.start() can leave its
	_active_limbo_lock held, and on Python 3.6 the exit then waits for it for good (multiCMD 1.60's fix).
	"""
	hung = _HUNG_STATVFS.get(mountpoint)
	if hung is not None:
		if hung.locked():
			return None
		del _HUNG_STATVFS[mountpoint]
	result = {}
	done = _thread.allocate_lock()
	done.acquire()
	def run():
		try:
			result['st'] = os.statvfs(mountpoint)
		except Exception as e:
			result['error'] = e
		finally:
			done.release()
	_thread.start_new_thread(run, ())
	if not done.acquire(True, timeout):
		_HUNG_STATVFS[mountpoint] = done
		return None
	if 'error' in result:
		raise result['error']
	return result['st']

def get_statvfs_use_size(mountpoint, timeout=None):
	"""Return (total_bytes, used_bytes, avail_bytes) like GNU df, or None if
	statvfs did not answer within `timeout` seconds (None = wait forever).
	An error statvfs answers with (EIO, a dead FUSE mount, a directory this user cannot search) is raised: it is
	no size of 0.

	used = (f_blocks - f_bfree) * frsize  — actual allocated blocks, not counting
	root-reserved space as used. avail = f_bavail * frsize (space non-root can use).
	FSUSE% should be used / (used + avail), matching df Use%.
	"""
	if timeout is None:
		st = os.statvfs(mountpoint)
	else:
		st = _statvfs_with_timeout(mountpoint, timeout)
		if st is None:
			return None
	block_size = st.f_frsize if st.f_frsize > 0 else st.f_bsize
	total = st.f_blocks * block_size
	avail = st.f_bavail * block_size
	used = (st.f_blocks - st.f_bfree) * block_size
	return total, used, avail

def read_discard_support(sysfs_block_path):
	if not sysfs_block_path or not os.path.isdir(sysfs_block_path):
		return 'N/A'
	dmbytes = read_int(os.path.join(sysfs_block_path, "queue", "discard_max_bytes"))
	return 'Yes' if dmbytes > 0 else 'No'

def get_real_sysfs_device_path(sysfs_block_path):
	"""
	Return the sysfs 'device' directory for this block node (resolves partition
	to its parent device as well).
	"""
	dev_link = os.path.join(sysfs_block_path, "device")
	try:
		return os.path.realpath(dev_link)
	except Exception:
		return dev_link

def read_model_and_serial(sysfs_block_path):
	if not sysfs_block_path or not os.path.isdir(sysfs_block_path):
		return '', ''
	device_path = get_real_sysfs_device_path(sysfs_block_path)
	model = read_text(os.path.join(device_path, "model"))
	serial = read_text(os.path.join(device_path, "serial"))
	if serial is None:
		serial = read_text(os.path.join(device_path, "wwid"))
	if model:
		model = " ".join(model.split())
	else:
		model = ''
	if serial:
		serial = " ".join(serial.split())
	else:
		serial = ''
	return model, serial

def read_size(sysfs_block_path):
	"""Bytes from sysfs (the kernel counts 512-byte sectors), or None when they cannot be read (a device that vanished
	after the listing): not read is not a size of 0."""
	if not sysfs_block_path or not os.path.isdir(sysfs_block_path):
		return None
	try:
		return int(read_text(os.path.join(sysfs_block_path, "size"))) * 512
	except (TypeError, ValueError):
		return None

MountEntry = namedtuple("MountEntry", ["MOUNTPOINT", "FSTYPE", "OPTIONS"])

def parse_mountinfo_line(line):
	"""Parse one /proc/self/mountinfo line into (device, MountEntry).

	>>> dev, ent = parse_mountinfo_line('998 997 0:34 /root / rw,relatime - btrfs /dev/sda3 rw')
	>>> dev, ent.MOUNTPOINT, ent.FSTYPE, ent.OPTIONS[:2]
	('/dev/sda3', '/', 'btrfs', ['rw', 'relatime'])
	>>> parse_mountinfo_line('too short') is None
	True
	"""
	# split on ' ' only: the kernel escapes space, tab, newline and backslash, so split() would also cut a mount point at U+00A0
	parts = line.rstrip('\n').split(' ')
	if len(parts) < 10:
		return None
	try:
		dash_idx = parts.index('-')
	except ValueError:
		return None
	if dash_idx < 6 or dash_idx + 2 >= len(parts):
		return None
	mount_point = _decode_proc_path(parts[4])
	mount_options_str = parts[5]
	fstype = parts[dash_idx + 1]
	device_name = _real_device(_decode_proc_path(parts[dash_idx + 2]))
	options = [x.strip() for x in mount_options_str.split(',') if x.strip()]
	return device_name, MountEntry(mount_point, fstype, options)

def _real_device(source):
	"""A mount source under /dev with its symlinks resolved (/dev/mapper/vg-lv to /dev/dm-0); any other source as it
	is: realpath would read the SMB share //server/share as the path /server/share.

	>>> _real_device('//user@server/My Share'), _real_device('server:/export')
	('//user@server/My Share', 'server:/export')
	"""
	return os.path.realpath(source) if source.startswith('/dev/') else source

def parse_darwin_mount_line(line):
	"""Parse one macOS mount(8) output line, `SOURCE on MOUNTPOINT (OPTIONS)`, into (device, MountEntry). The source
	runs to the first " on /" (a mount point is absolute), the options are in the last parentheses, and the mount
	point is what lies between, so either may hold spaces, and the mount point " (".

	>>> dev, ent = parse_darwin_mount_line('/dev/disk3s1 on / (apfs, local, journaled)')
	>>> ent.MOUNTPOINT, ent.FSTYPE, ent.OPTIONS[1]
	('/', 'apfs', 'local')
	>>> parse_darwin_mount_line('//me@nas/My Share on /Volumes/My Share (smbfs, nodev, nosuid, mounted by me)')[0]
	'//me@nas/My Share'
	>>> parse_darwin_mount_line('/dev/disk4s1 on /Volumes/Backup (old) (msdos, local)')[1].MOUNTPOINT
	'/Volumes/Backup (old)'
	>>> parse_darwin_mount_line('//me@nas/Music on NAS on /Volumes/Music (smbfs, nodev)')[0]
	'//me@nas/Music on NAS'
	>>> parse_darwin_mount_line('not a mount line') is None
	True
	"""
	match = re.match(r"^(.+?)\s+on\s+(/.*)\s+\(([^()]*)\)$", line)
	if not match:
		return None
	device_name = _real_device(match.group(1))
	mount_point = match.group(2)
	options = [x.strip() for x in match.group(3).split(",") if x.strip()]
	fstype = options[0] if options else ""
	return device_name, MountEntry(mount_point, fstype, options)

def parseMount(timeout=0, unanswered=None):
	"""Map device -> [MountEntry]. timeout: seconds macOS's `mount` may go without output (0: no limit).
	unanswered: a dict that gets 'mount': macOS's `mount`'s return code when it did not answer in full (124: the
	timeout stopped it; 127: not found; any other: it failed). What it printed is still read."""
	mount_table = defaultdict(list)
	def add(parsed):
		# Skip autofs triggers: stat-ing them mounts the target (df skips them
		# too); the real filesystem shows up as its own entry once mounted.
		if parsed and parsed[1].FSTYPE != 'autofs':
			device_name, entry = parsed
			mount_table[device_name].append(entry)
	if IS_DARWIN:
		task = multiCMD.run_command(MOUNT_PATH, timeout=timeout, quiet=True, return_object=True, use_sudo=False)
		if task.returncode != 0 and unanswered is not None:
			unanswered['mount'] = task.returncode
		for line in task.stdout:
			add(parse_darwin_mount_line(line))
		return mount_table
	try:
		# As os.fsdecode reads a path: a mount point with bytes that are not UTF-8 (or not ASCII, Python 3.6 in the C
		# locale) reaches statvfs as the same bytes. 1.63 dropped them, and its statvfs failed (FSUSE% ERROR).
		with open(MOUNTINFO_PATH, 'r', encoding=sys.getfilesystemencoding(), errors='surrogateescape') as f:
			for line in f:
				add(parse_mountinfo_line(line))
	except Exception as e:
		debug_exc('parseMount', e)
	return mount_table

def get_blocks():
	if IS_DARWIN:
		# On macOS, enumerate /dev/diskN, slices (diskNsM) and APFS snapshot
		# nodes (diskNsMsK — the sealed system volume mounted at / on 11+).
		block_devices = []
		try:
			for entry in os.listdir("/dev"):
				if re.match(r"^disk\d+(s\d+)*$", entry):
					block_devices.append(f"/dev/{entry}")
		except Exception:
			pass
		return sorted(block_devices)
	# Linux: the entries in /sys/class/block that have a device number (`dev`), as lsblk lists them: a hidden NVMe
	# multipath path node (nvme3c3n1) has none, no /dev node, and its namespace (nvme3n1) is the same disk.
	block_devices = []
	try:
		for entry in os.listdir("/sys/class/block"):
			if os.path.isfile(os.path.join("/sys/class/block", entry, "dev")):
				block_devices.append(f'/dev/{entry}')
	except Exception as e:
		debug_exc('get_blocks linux', e)
	return block_devices

def is_block_device(devpath):
	try:
		st_mode = os.stat(devpath).st_mode
		return stat.S_ISBLK(st_mode)
	except Exception:
		return False

def get_mapper_path(device_name):
	"""Map /dev/dm-N to its /dev/mapper/<name> alias (e.g. pve-root); other
	devices are returned unchanged."""
	if IS_DARWIN or not os.path.basename(device_name).startswith('dm-'):
		return device_name
	dm_name = read_text(os.path.join('/sys/class/block', os.path.basename(device_name), 'dm', 'name'))
	return '/dev/mapper/' + dm_name if dm_name else device_name

def display_device_name(device_path, full):
	"""Shown NAME: the full path with -R/--full, else without the /dev(/mapper)/ prefix.

	>>> display_device_name('/dev/mapper/pve-root', False)
	'pve-root'
	>>> display_device_name('/dev/sda1', False)
	'sda1'
	>>> display_device_name('/dev/sda1', True)
	'/dev/sda1'
	"""
	if full:
		return device_path
	for prefix in ('/dev/mapper/', '/dev/'):
		if device_path.startswith(prefix):
			return device_path[len(prefix):]
	return device_path

def device_names(device):
	"""The names -D matches a pattern against: the device path, the /dev/mapper/ path of a device-mapper device, and
	each without its /dev(/mapper)/ prefix (the kernel name sda1 or dm-0, and the mapper name pve-root, which NAME
	shows). 1.65 matched only the paths.

	>>> device_names('/dev/sda1')
	['/dev/sda1', 'sda1']
	>>> device_names('server:/export')
	['server:/export']
	"""
	names = []
	for path in (device, get_mapper_path(device)):
		for name in (path, display_device_name(path, False)):
			if name not in names:
				names.append(name)
	return names

def has_sysfs_device(disk):
	"""True if the disk is backed by real hardware (sysfs 'device' link).

	loop, dm, md, zram and nbd devices have no such link and no SMART data.
	"""
	return os.path.exists(os.path.join('/sys/class/block', os.path.basename(disk), 'device'))

def has_smart(parent_name):
	"""True if SMART should be readable for this disk: a hardware-backed disk
	on Linux, any disk on macOS. A blank SMART value on such a disk would mean
	"not checked", so it is shown as NO SMARTCTL / UNKNOWN instead."""
	return bool(parent_name) and (IS_DARWIN or has_sysfs_device(parent_name))

def is_squashfs_loop(device_name, fstype):
	"""True for a squashfs image on a loop device (snaps, AppImages): read-only
	and always 100% full, so it is hidden unless --show_squashfs.

	>>> is_squashfs_loop('/dev/loop0', 'squashfs')
	True
	>>> is_squashfs_loop('/dev/loop1', 'ext4'), is_squashfs_loop('/dev/sdb1', 'squashfs')
	(False, False)
	"""
	return fstype == 'squashfs' and os.path.basename(device_name).startswith('loop')

def get_partition_parent_name(name):
	if not name:
		return None
	name = os.path.basename(name)
	if IS_DARWIN:
		match = re.match(r"^(disk\d+)(s\d+)+$", name)
		if match:
			parent = os.path.join("/dev", match.group(1))
			return parent if is_block_device(parent) else None
		dev = os.path.join("/dev", name)
		return dev if is_block_device(dev) else None
	sysfs_block_path = os.path.realpath(os.path.join('/sys/class/block', name))
	if not sysfs_block_path or not os.path.isdir(sysfs_block_path):
		return None
	part_file = os.path.join(sysfs_block_path, "partition")
	if not os.path.exists(part_file):
		return os.path.join('/dev', name) if is_block_device(os.path.join('/dev', name)) else None
	parent = os.path.basename(os.path.dirname(sysfs_block_path))
	return os.path.join('/dev', parent) if parent and parent != name else None

# Kernel block layer always reports /sys/block/*/stat sector counts in 512-byte
# units, regardless of queue/hw_sector_size or logical_block_size.
STAT_SECTOR_BYTES = 512

def get_read_write_rate_throughput_iter(sysfs_block_path):
	"""Yield (read_Bps, write_Bps) samples for a block device, (None, None) for one that could not be read: macOS,
	which has no per-device throughput to read, a device gone from sysfs, an unreadable or short stat.

	The first sample read is a lifetime busy-time average: total bytes transferred
	divided by time spent doing I/O since boot (from the stat time fields).
	That gives an immediate non-zero estimate without waiting for a poll interval.

	Later samples are interval rates: delta bytes / wall-clock elapsed since the
	previous sample read (used by watch mode after the first refresh). A counter below
	the previous sample's was reset in between (see _interval_rate): None for that interval.
	"""
	if IS_DARWIN or not sysfs_block_path or not os.path.isdir(sysfs_block_path):
		while True:
			yield None, None
	rx_path = os.path.join(sysfs_block_path, "stat")
	previous = None  # (time, bytes read, bytes written) of the last sample read
	while True:
		try:
			with open(rx_path, "r", encoding="utf-8", errors="ignore") as f:
				# fields: https://www.kernel.org/doc/html/latest/block/stat.html
				# 2 - sectors read, 3 - time spent reading (ms), 6 - sectors written, 7 - time spent writing (ms)
				fields = [int(x) for x in f.read().split()[:8]]
			now = time.monotonic()
			bytes_read, bytes_written = fields[2] * STAT_SECTOR_BYTES, fields[6] * STAT_SECTOR_BYTES
			read_time, write_time = fields[3] / 1000.0, fields[7] / 1000.0
		except (OSError, ValueError, IndexError) as e:
			debug_exc('throughput', e)
			yield None, None
			continue
		if previous is None:
			read_throughput = int(bytes_read / read_time) if read_time > 0 else 0
			write_throughput = int(bytes_written / write_time) if write_time > 0 else 0
		else:
			elapsed_time = now - previous[0]
			read_throughput = _interval_rate(bytes_read - previous[1], elapsed_time)
			write_throughput = _interval_rate(bytes_written - previous[2], elapsed_time)
		previous = (now, bytes_read, bytes_written)
		yield read_throughput, write_throughput

def _interval_rate(delta_bytes, elapsed_time):
	"""Bytes per second over one interval, or None when the counter went back: it was reset in between (the device
	removed and added again under its name, a counter that wrapped), so what the interval moved is not known.

	>>> _interval_rate(2048, 2.0), _interval_rate(0, 2.0), _interval_rate(-512, 2.0)
	(1024, 0, None)
	"""
	if delta_bytes < 0:
		return None
	return int(delta_bytes / elapsed_time) if elapsed_time > 0 else 0

def natural_sort_key(text):
	"""Sort key that orders embedded numbers numerically.

	>>> sorted(['sda10', 'sda2', 'sda1'], key=natural_sort_key)
	['sda1', 'sda2', 'sda10']
	"""
	# re.split with a capture group alternates text/number, so positions line up.
	return [int(part) if i % 2 else part for i, part in enumerate(re.split(r'(\d+)', text))]

def _remaining(deadline):
	"""Seconds left until a time.monotonic() deadline (None = no deadline)."""
	if deadline is None:
		return None
	return max(0.0, deadline - time.monotonic())

def _boot_seconds():
	"""Seconds since boot, the clock /proc/<pid>/stat starttime counts from.
	Not /proc/uptime: lxcfs shows a container's own uptime there. 7 is CLOCK_BOOTTIME on Linux (Python 3.6 lacks the name)."""
	return time.clock_gettime(getattr(time, 'CLOCK_BOOTTIME', 7))

def find_stuck_smartctl(older_than, proc='/proc'):
	"""Set of disks (real paths) that already have a smartctl running for more
	than `older_than` seconds, from an earlier refresh, run, cron or other tool.

	On a dying disk smartctl sits in uninterruptible I/O and can't be killed, so
	starting another one only adds to the pile. Linux only: no /proc, empty set.
	Only a smartctl's cmdline is read (and that of a process whose comm is a
	number, see below): reading another process's can block on its memory (swap
	on a dead disk, a wedged mm lock), and stat touches none.
	"""
	stuck = set()
	try:
		pids = [p for p in os.listdir(proc) if p.isdigit()]
		boot = _boot_seconds()
		clk_tck = os.sysconf('SC_CLK_TCK')
	except (AttributeError, OSError, ValueError):
		return stuck
	for pid in pids:
		try:
			stat = read_text(os.path.join(proc, pid, 'stat'))
			# comm (field 2, the executable's basename) may hold spaces and parentheses:
			# it runs to the last ')', and the numbered fields follow it.
			comm = stat[stat.index('(') + 1:stat.rindex(')')]
			# sudo runs a command pinned by digest through its file descriptor (fexecve):
			# before Linux 6.14 its comm is then that number, so argv[0] tells.
			if comm != 'smartctl' and not comm.isdigit():
				continue
			starttime = int(stat.rsplit(')', 1)[1].split()[19])
			if boot - starttime / clk_tck > older_than:
				argv = read_text(os.path.join(proc, pid, 'cmdline')).split('\0')
				if comm.isdigit() and os.path.basename(argv[0]) != 'smartctl':
					continue
				stuck.update(os.path.realpath(a) for a in argv[1:] if a.startswith('/dev/'))
		except (AttributeError, IndexError, OSError, ValueError):
			continue  # gone or unreadable: not ours to report
	return stuck

# What `smartctl -n standby` prints when it skips a spun-down drive instead of
# waking it: `Device is in <mode> mode, exit(2)`, where <mode> is SLEEP, STANDBY
# or STANDBY_Y (ATA), or for SCSI/SAS also LOW POWER, STANDBY BY TIMER, STANDBY
# BY COMMAND, STANDBY_Y BY TIMER or STANDBY_Y BY COMMAND (smartctl 7.5,
# scsiprint.cpp). IDLE modes are still spinning and are checked as usual.
SMART_STANDBY_RE = re.compile(r'device is in (sleep|standby|low power)[\w ]* mode')

def parse_smart_health(lines):
	"""Extract the health verdict from `smartctl -n standby -H` output.

	>>> parse_smart_health(['SMART overall-health self-assessment test result: PASSED'])
	'OK'
	>>> parse_smart_health(['SMART Health Status: OK'])
	'OK'
	>>> parse_smart_health(['Smartctl open device: /dev/sda failed: Permission denied'])
	'DENIED'
	>>> parse_smart_health(['/dev/sda: Unable to detect device type'])
	''
	>>> parse_smart_health(['Device is in STANDBY mode, exit(2)'])
	'STANDBY'
	>>> parse_smart_health(['Device is in STANDBY BY TIMER mode, exit(2)'])
	'STANDBY'
	"""
	for line in lines:
		line = line.lower()
		if SMART_STANDBY_RE.search(line):
			return 'STANDBY'
		if "health" in line:
			return line.rpartition(':')[2].strip().upper().replace('PASSED', 'OK')
		if "denied" in line:
			return 'DENIED'
	return ''

ALL_OUTPUT_FIELDS = ["NAME", "FSTYPE", "SIZE", "FSUSE%", "MOUNTPOINT", "SMART", "LABEL", "UUID", "MODEL", "SERIAL", "DISCARD", "READ", "WRITE"]

def resolve_output_fields(output, exclude):
	"""Selected columns in order: -o (every column for "all") minus -x.
	Unknown names are reported on stderr and dropped.

	>>> resolve_output_fields('all', 'uuid, LABEL')[:5]
	['NAME', 'FSTYPE', 'SIZE', 'FSUSE%', 'MOUNTPOINT']
	>>> 'UUID' in resolve_output_fields('all', 'uuid, LABEL')
	False
	>>> resolve_output_fields('name, size', '')
	['NAME', 'SIZE']
	"""
	if output == "all":
		output_fields = list(ALL_OUTPUT_FIELDS)
	else:
		output_fields = [x.strip().upper() for x in output.split(',')]
		for field in output_fields:
			if field not in ALL_OUTPUT_FIELDS:
				print(f"Ignoring invalid output field: {field}.", file=sys.stderr)
		output_fields = [f for f in output_fields if f in ALL_OUTPUT_FIELDS]
	if exclude:
		exclude_fields = [x.strip().upper() for x in exclude.split(',')]
		for field in exclude_fields:
			if field in output_fields:
				output_fields.remove(field)
	return output_fields

def keep_fstype(device_name, fstype, formated_only, show_squashfs):
	"""Row filters that only need the filesystem type, checked before the
	costly statvfs/sysfs reads: -F drops unformatted entries, and squashfs
	loop images are hidden unless --show_squashfs.

	>>> keep_fstype('/dev/sda1', '', True, False), keep_fstype('/dev/sda1', 'ext4', True, False)
	(False, True)
	>>> keep_fstype('/dev/loop0', 'squashfs', False, False), keep_fstype('/dev/loop0', 'squashfs', False, True)
	(False, True)
	"""
	if formated_only and not fstype:
		return False
	return show_squashfs or not is_squashfs_loop(device_name, fstype)

def df_use_percent(used_bytes, avail_bytes):
	"""FSUSE% like GNU df Use%: used / (used + avail for non-root), rounded
	up when not exact (coreutils-style); N/A when there is no space at all.

	>>> df_use_percent(350, 650), df_use_percent(1, 2), df_use_percent(0, 0)
	('35%', '34%', 'N/A')
	"""
	fs_denom = used_bytes + avail_bytes
	if fs_denom <= 0:
		return "N/A"
	pct = (used_bytes * 100) // fs_denom
	if (used_bytes * 100) % fs_denom:
		pct += 1
	return f"{pct}%"

def format_size(size_bytes, print_bytes, use_1024):
	"""SIZE cell: raw bytes with -b (and for -J), else human-readable.

	>>> format_size(1536, True, True), format_size(1536, False, True), format_size(1500, False, False)
	('1536', '1.50 KiB', '1.50 KB')
	"""
	if print_bytes:
		return str(size_bytes)
	return multiCMD.format_bytes(size_bytes, use_1024_bytes=use_1024, to_str=True) + 'B'

def format_rate(bytes_per_sec, print_bytes, use_1024):
	"""READ/WRITE cell: raw bytes/s with -b (and for -J), else human-readable.

	>>> format_rate(2048, True, True), format_rate(2048, False, True)
	('2048', '2 KiB/s')
	"""
	if print_bytes:
		return str(bytes_per_sec)
	return multiCMD.format_bytes(bytes_per_sec, use_1024_bytes=use_1024, to_str=True, str_format='.0f') + 'B/s'

def filter_rows(rows, filter_patterns, invert_match):
	"""Keep the header and the rows where any cell matches a pattern (or
	where none does, with invert_match).

	>>> rows = [['NAME', 'FSTYPE'], ['sda1', 'ext4'], ['sdb1', 'xfs']]
	>>> filter_rows(rows, ['ext'], False)
	[['NAME', 'FSTYPE'], ['sda1', 'ext4']]
	>>> filter_rows(rows, ['ext'], True)
	[['NAME', 'FSTYPE'], ['sdb1', 'xfs']]
	"""
	pattern = compile_filter_pattern(filter_patterns)
	return [rows[0]] + [row for row in rows[1:] if any(pattern.search(field) for field in row) != bool(invert_match)]

def start_smartctl(block_devices, timeout):
	"""Start `smartctl -n standby -H` on the disk of each of block_devices that has SMART, every one in one multiCMD call
	that does not wait: with --sudo (multiCMD.set_sudo) the only call that runs under sudo, so a refresh signs in once
	(one `sudo -v`, the password prompt's on a terminal; with no terminal and a password sudo, one failed login), and no
	call, so no sudo, when no disk needs one. Returns {disk: its Task}, None for a disk where a smartctl older than
	timeout is still running (find_stuck_smartctl), which gets no new one."""
	smart_infos = {}
	disks = []
	stuck_disks = None
	for block_device in block_devices:
		disk = get_partition_parent_name(block_device)
		if disk in smart_infos or not has_smart(disk):
			continue
		if stuck_disks is None:
			stuck_disks = find_stuck_smartctl(timeout) if timeout else set()
		smart_infos[disk] = None
		if os.path.realpath(disk) not in stuck_disks:
			disks.append(disk)
	if disks:
		# max_threads=0: all at once, as one call each did (a call that does not wait runs one at a time by default)
		tasks = multiCMD.run_commands([f'{SMARTCTL_PATH} -n standby -H {disk}' for disk in disks], timeout=timeout,
			max_threads=0, quiet=True, wait_for_return=False, return_object=True)
		smart_infos.update(zip(disks, tasks))
	return smart_infos

def get_drives_info(print_bytes = False, use_1024 = False, mounted_only=False, best_only=False,
					formated_only=False, show_zero_size_devices=False,show_squashfs=False,pseudo=False,tptDict=None,
					full=False,active_only=False,output="all",exclude="",
					filter_patterns=None,invert_match=False,match_devname_only=False,timeout=None,
					debug=False,cut=None,unanswered=None):
	"""Rows of the table, header first. unanswered: a dict that gets, for each command that did not answer in full
	('diskutil', 'mount', 'lsblk'; see CUT_WHAT), its return code. `mount` (macOS) is always recorded, `diskutil` when a
	column it fills is collected, `lsblk` only when FSTYPE, UUID, MODEL or SERIAL is collected, or -F. 124 the timeout
	stopped it (or it was still running at the deadline), 127 not found, any other it failed. cut: a list that gets the
	name of each command the timeout stopped (as in 1.62; unanswered has them too).

	-F, -A and the size filters drop a row only on a value that was read: a SIZE diskutil or sysfs did not give is not
	a zero size, a blank FSTYPE whose source did not answer in full is not "no filesystem", and throughput not read
	(macOS has none to read) is not idle. Such a row stays, with SIZE, FSTYPE, READ or WRITE blank. A pattern is matched
	against what was read, so it can still drop a row whose value was not. A mount whose statvfs failed stays
	too, with SIZE blank and FSUSE% ERROR (one that hung: TIMEOUT)."""
	global _DEBUG_MODE
	if debug:
		_DEBUG_MODE = True
	# None (the default for library callers) means no limit, as 0 does; multiCMD takes only a number.
	timeout = timeout or 0
	if unanswered is None:
		unanswered = {}
	if tptDict is None:
		tptDict = {}
	output_fields = resolve_output_fields(output, exclude)
	if not output_fields:
		print("No valid output fields specified.", file=sys.stderr)
		return []
	output_list = [output_fields]
	output_fields_set = set(output_fields)
	# Filters may need data that isn't a displayed column (-F needs FSTYPE).
	collect_fields = (output_fields_set | {'FSTYPE'}) if formated_only else output_fields_set
	block_devices = get_blocks()
	for stale_device in [k for k in tptDict if k not in block_devices]:
		del tptDict[stale_device]
	smart_infos = start_smartctl(block_devices, timeout) if 'SMART' in output_fields_set and SMARTCTL_PATH else {}
	smart_status = {}
	# One deadline for the whole refresh: a smartctl stuck in D-state on a dying
	# disk can't be killed, so waiting `timeout` per partition would add up. It starts
	# once sudo has signed in (start_smartctl), so a password prompt takes none of it.
	deadline = time.monotonic() + timeout if timeout else None
	macos_info = {}
	if IS_DARWIN and {'SIZE','FSTYPE','UUID','LABEL','MODEL','SERIAL','DISCARD'}.intersection(collect_fields):
		macos_info = get_macos_diskutil_info(timeout=timeout, unanswered=unanswered)
	if (not IS_DARWIN) and LSBLK_FIELDS.intersection(collect_fields):
		lsblk_cmd = 'lsblk -b -n -p -o NAME,SIZE,FSTYPE,UUID,LABEL,MODEL,SERIAL -P'
		lsblk_result = multiCMD.run_command(lsblk_cmd, timeout=timeout, quiet=True, wait_for_return=False, return_object=True,
			use_sudo=False)
	for block_device in block_devices:
		if block_device not in tptDict:
			if IS_DARWIN:
				tptDict[block_device] = get_read_write_rate_throughput_iter(block_device)
			else:
				sysfs_block_path = os.path.join('/sys/class/block', os.path.basename(block_device))
				tptDict[block_device] = get_read_write_rate_throughput_iter(sysfs_block_path)
	mount_table = parseMount(timeout, unanswered=unanswered)
	target_devices = set(block_devices)
	if pseudo:
		target_devices.update(mount_table.keys())
	if filter_patterns and match_devname_only:
		pattern = compile_filter_pattern(filter_patterns)
		filtered_devices = set()
		for device in target_devices:
			match = any(pattern.search(name) for name in device_names(device))
			if (match and not invert_match) or (not match and invert_match):
				filtered_devices.add(device)
		target_devices = filtered_devices
	target_devices = sorted(target_devices, key=natural_sort_key)
	uuid_dict = {}
	if 'UUID' in output_fields_set:
		uuid_dict = build_symlink_dict("/dev/disk/by-uuid")
	label_dict = {}
	if 'LABEL' in output_fields_set:
		label_dict = build_symlink_dict("/dev/disk/by-label")
	fstype_dict = {}
	size_dict = {}
	model_dict = {}
	serial_dict = {}
	# Whether a blank FSTYPE of an unmounted device was read (its source answered in full: on Linux lsblk exited 0, on
	# macOS neither diskutil nor mount is in `unanswered`), so -F may drop it. On Linux that is one answer for all of
	# lsblk's output, not one per device it listed: what lsblk leaves out (RAM disks, empty devices, a device that just
	# went away) is not for -F to show.
	fstype_answered = IS_DARWIN and 'diskutil' not in unanswered and 'mount' not in unanswered
	if (not IS_DARWIN) and LSBLK_FIELDS.intersection(collect_fields):
		lsblk_result.thread.join(_remaining(deadline))
		# still running when the refresh's deadline came: as good as stopped at --timeout
		returncode = TIMEOUT_RETURNCODE if lsblk_result.thread.is_alive() else lsblk_result.returncode
		if returncode == 0:
			fstype_answered = True
			populate_lsblk_dicts(lsblk_result.stdout, collect_fields, uuid_dict, fstype_dict, label_dict, size_dict,
								model_dict=model_dict, serial_dict=serial_dict)
		elif LSBLK_NOTE_FIELDS.intersection(collect_fields):
			# SIZE and LABEL have sources of their own
			unanswered['lsblk'] = returncode
	if IS_DARWIN:
		for devname, info in macos_info.items():
			if 'UUID' in output_fields_set and info.get('UUID'):
				uuid_dict[devname] = info['UUID']
			if 'FSTYPE' in collect_fields and info.get('FSTYPE'):
				fstype_dict[devname] = info['FSTYPE']
			if 'LABEL' in output_fields_set and info.get('LABEL'):
				label_dict[devname] = info['LABEL']
	for device_name in target_devices:
		if mounted_only and device_name not in mount_table:
			continue
		device_properties = defaultdict(str)
		device_properties['NAME'] = display_device_name(get_mapper_path(device_name), full)
		# fstype, size, fsuse%, mountpoint, rtpt, wtpt, lable, uuid are partition specific
		# smart, model, serial, discard are device specific, and only for block devices
		# fstype, size, fsuse%, mountpoint does not require block device and can have multiple values per device
		has_node = is_block_device(device_name)
		listed = not IS_DARWIN and device_name in block_devices
		parent_name = get_partition_parent_name(device_name) if has_node or listed else None
		if has_node:
			if 'MODEL' in output_fields_set or 'SERIAL' in output_fields_set:
				if IS_DARWIN:
					di = macos_info.get(parent_name or device_name, {})
					device_properties['MODEL'] = di.get('MODEL', '')
					device_properties['SERIAL'] = di.get('SERIAL', '')
				else:
					# Prefer udev values from lsblk (full model, real serial); sysfs only
					# has the 16-byte SCSI model and falls back to the WWN for serial.
					parent_sysfs_path = os.path.realpath(os.path.join('/sys/class/block', os.path.basename(parent_name))) if parent_name else None
					sysfs_model, sysfs_serial = read_model_and_serial(parent_sysfs_path)
					device_properties['MODEL'] = model_dict.get(parent_name) or sysfs_model
					device_properties['SERIAL'] = serial_dict.get(parent_name) or sysfs_serial
			if 'DISCARD' in output_fields_set:
				if IS_DARWIN:
					di = macos_info.get(parent_name or device_name, {})
					device_properties['DISCARD'] = di.get('DISCARD', 'N/A')
				else:
					parent_sysfs_path = os.path.realpath(os.path.join('/sys/class/block', os.path.basename(parent_name))) if parent_name else None
					device_properties['DISCARD'] = read_discard_support(parent_sysfs_path)
		# SMART is the whole disk's: a partition with no /dev node of its own reads its disk's when the disk's node is here
		if has_node or (parent_name and is_block_device(parent_name)):
			if parent_name in smart_infos:
				if parent_name not in smart_status:
					smart_info_obj = smart_infos[parent_name]
					if smart_info_obj is not None:
						smart_info_obj.thread.join(_remaining(deadline))
					if smart_info_obj is None or smart_info_obj.thread.is_alive():
						smart_status[parent_name] = 'TIMEOUT'
					else:
						# smartctl answered but gave no verdict (RAID HBA, unsupported device).
						smart_status[parent_name] = parse_smart_health(smart_info_obj.stdout) or 'UNKNOWN'
				device_properties['SMART'] = smart_status[parent_name]
			elif 'SMART' in output_fields_set and not SMARTCTL_PATH and has_smart(parent_name):
				device_properties['SMART'] = 'NO SMARTCTL'
		elif 'SMART' in output_fields_set and listed and has_sysfs_device(parent_name or device_name):
			# a hardware disk that sysfs lists but this system has no /dev node for, nor for its disk (a container that
			# sees the host's /sys): its SMART can't be read, and a blank would count as healthy
			device_properties['SMART'] = 'UNKNOWN'
		# -A drops a device only on throughput read as none (one not read, as on macOS, is not idle), and keeps a mount
		# of it that failed, below
		idle = False
		if device_name in tptDict:
			read_bps, write_bps = next(tptDict[device_name])
			idle = active_only and read_bps == 0 and write_bps == 0
			device_properties['READ'] = '' if read_bps is None else format_rate(read_bps, print_bytes, use_1024)
			device_properties['WRITE'] = '' if write_bps is None else format_rate(write_bps, print_bytes, use_1024)
		if device_name in label_dict:
			device_properties['LABEL'] = label_dict[device_name]
		if device_name in uuid_dict:
			device_properties['UUID'] = uuid_dict[device_name]
		mount_points = mount_table.get(device_name, [])
		if best_only:
			if mount_points:
				mount_points = [sorted(mount_points, key=lambda x: len(x.MOUNTPOINT))[0]]
		if mount_points:
			for mount_entry in mount_points:
				device_properties['FSTYPE'] = mount_entry.FSTYPE
				if not keep_fstype(device_name, mount_entry.FSTYPE, formated_only, show_squashfs):
					continue
				device_properties['MOUNTPOINT'] = mount_entry.MOUNTPOINT
				statvfs_wait = None if deadline is None else max(_remaining(deadline), STATVFS_MIN_WAIT)
				try:
					usage = get_statvfs_use_size(device_properties['MOUNTPOINT'], timeout=statvfs_wait)
					not_read = 'TIMEOUT'  # statvfs gave no answer in time
				except Exception as e:
					debug_exc('statvfs', e)
					usage, not_read = None, 'ERROR'  # statvfs answered with an error
				if usage is None:
					# A hung or failing mount: always show it, it's what you'd want to see (-A too). No size was read,
					# which is not a size of 0, so the row stays and FSUSE% says why it has no number.
					device_properties['SIZE'] = ''
					device_properties['FSUSE%'] = not_read
					output_list.append([device_properties[output_field] for output_field in output_fields])
					continue
				size_bytes, used_bytes, avail_bytes = usage
				if idle or (size_bytes == 0 and not show_zero_size_devices):
					continue
				device_properties['FSUSE%'] = df_use_percent(used_bytes, avail_bytes)
				device_properties['SIZE'] = format_size(size_bytes, print_bytes, use_1024)
				output_list.append([device_properties[output_field] for output_field in output_fields])
		elif not idle:
			device_properties['FSTYPE'] = fstype_dict.get(device_name, '')
			# fstype_dict only holds non-empty types. Squashfs hiding is best effort
			# here: it is only filled when FSTYPE is collected (an output column or -F).
			fstype_read = fstype_answered and (not IS_DARWIN or device_name in macos_info)
			if not keep_fstype(device_name, device_properties['FSTYPE'], formated_only and fstype_read, show_squashfs):
				continue
			if IS_DARWIN:
				# None: diskutil did not run, was stopped before this device, or gave it no size.
				size_bytes = macos_info.get(device_name, {}).get('SIZE_BYTES')
			else:
				size_bytes = size_dict.get(device_name)
				if size_bytes is None:
					size_bytes = read_size(os.path.join('/sys/class/block', os.path.basename(device_name)))
			if size_bytes == 0 and not show_zero_size_devices:
				continue
			device_properties['SIZE'] = '' if size_bytes is None else format_size(size_bytes, print_bytes, use_1024)
			output_list.append([device_properties[output_field] for output_field in output_fields])
	if filter_patterns and not match_devname_only:
		output_list = filter_rows(output_list, filter_patterns, invert_match)
	elif invert_match and not filter_patterns:
		# if no patterns but invert_match is set, return only header (with or without -D)
		output_list = [output_list[0]]
	if cut is not None:
		cut.extend(command for command, returncode in unanswered.items() if returncode == TIMEOUT_RETURNCODE)
	return output_list


def printable(text):
	r"""Escape non-printable characters (ESC, BEL, newline, bidi overrides...)
	as \xNN / \uNNNN so labels, models and mount paths, which anyone with a
	USB stick can set, can't drive the terminal or fake table rows.

	>>> printable('pwned\x1b[2J')
	'pwned\\x1b[2J'
	>>> printable('/mnt/a b')
	'/mnt/a b'
	"""
	if text.isprintable():
		return text
	escaped = []
	for c in text:
		code = ord(c)
		if c.isprintable():
			escaped.append(c)
		elif code < 0x100:
			escaped.append('\\x%02x' % code)
		elif code < 0x10000:
			escaped.append('\\u%04x' % code)
		else:
			escaped.append('\\U%08x' % code)
	return ''.join(escaped)

def drop_empty_columns(rows):
	"""Remove columns whose value is empty in every data row (e.g. LABEL when
	no filesystem is labelled, SMART without smartctl). A header-only table is
	returned unchanged.

	>>> drop_empty_columns([['NAME', 'LABEL', 'SMART'], ['sda1', '', 'OK'], ['sda2', '', '']])
	[['NAME', 'SMART'], ['sda1', 'OK'], ['sda2', '']]
	>>> drop_empty_columns([['NAME', 'LABEL']])
	[['NAME', 'LABEL']]
	"""
	if len(rows) < 2:
		return rows
	keep = [i for i in range(len(rows[0])) if any(str(row[i]).strip() for row in rows[1:])]
	return [[row[i] for i in keep] for row in rows]

def _parse_percent(value):
	"""FSUSE% cell to an int percent, or None for '', N/A, TIMEOUT or ERROR.

	>>> _parse_percent('35%'), _parse_percent('N/A'), _parse_percent('TIMEOUT'), _parse_percent('ERROR')
	(35, None, None, None)
	"""
	return int(value[:-1]) if value.endswith('%') and value[:-1].isdigit() else None

# --check: the columns it looks at, SMART values that are fine ('' = virtual
# device with no SMART, STANDBY = spun down, checked when next awake), and
# SMART values that mean the disk wasn't checked.
CHECK_FIELDS = ('FSUSE%', 'SMART')
SMART_HEALTHY = ('', 'OK', 'STANDBY')
SMART_UNKNOWN = ('NO SMARTCTL', 'UNKNOWN', 'DENIED')
# --check exit status, Nagios-style: problems beat unknowns.
CHECK_OK, CHECK_PROBLEM, CHECK_UNKNOWN = 0, 1, 3
EXIT_PIPE_CLOSED = 141  # the reader went away (`statblk | head`): 128 + SIGPIPE, as a shell reports it

def check_rows(rows, max_use):
	"""Return (rows to report, exit status) for --check.

	A problem (status 1) is SMART that isn't healthy or unknown (FAILED!,
	vendor failure text, a hung smartctl), FSUSE% at or above max_use, or a
	mount that timed out. Otherwise SMART that couldn't be read, or a mount
	whose use statvfs failed to read (FSUSE% ERROR), is reported (status 3),
	since a blank result would hide that it wasn't checked.
	A check whose column is missing (excluded with -x) is skipped.

	>>> rows = [['NAME', 'FSUSE%', 'SMART'], ['sda1', '42%', 'OK'], ['sda2', '95%', 'OK'], ['sdb', '', 'UNKNOWN']]
	>>> check_rows(rows, 90)
	([['NAME', 'FSUSE%', 'SMART'], ['sda2', '95%', 'OK'], ['sdb', '', 'UNKNOWN']], 1)
	>>> check_rows([rows[0], rows[1], rows[3]], 90)
	([['NAME', 'FSUSE%', 'SMART'], ['sdb', '', 'UNKNOWN']], 3)
	>>> check_rows([rows[0], ['sda3', 'ERROR', 'OK']], 90)
	([['NAME', 'FSUSE%', 'SMART'], ['sda3', 'ERROR', 'OK']], 3)
	"""
	if not rows:
		return rows, CHECK_OK
	header = rows[0]
	use_i = header.index('FSUSE%') if 'FSUSE%' in header else None
	smart_i = header.index('SMART') if 'SMART' in header else None
	def row_status(row):
		if use_i is not None:
			pct = _parse_percent(row[use_i])
			if row[use_i] == 'TIMEOUT' or (pct is not None and pct >= max_use):
				return CHECK_PROBLEM
		if smart_i is not None and row[smart_i] not in SMART_HEALTHY:
			return CHECK_UNKNOWN if row[smart_i] in SMART_UNKNOWN else CHECK_PROBLEM
		# statvfs failed on the mount: its use was not read (the disk's SMART above still counts)
		return CHECK_UNKNOWN if use_i is not None and row[use_i] == 'ERROR' else CHECK_OK
	statuses = [row_status(row) for row in rows[1:]]
	reported = [header] + [row for row, st in zip(rows[1:], statuses) if st != CHECK_OK]
	if CHECK_PROBLEM in statuses:
		return reported, CHECK_PROBLEM
	return reported, CHECK_UNKNOWN if CHECK_UNKNOWN in statuses else CHECK_OK

def nothing_to_check(table, filters):
	"""Why --check could judge nothing from `table` (get_drives_info's rows, header first; empty when no output field
	is valid), after the `filters` named on the command line: no checked column (-x leaves out both, which is also the
	only way to be left no valid output field), no data row, or no row with a value in a checked column (an unmounted
	loop, zram or device-mapper device has no FSUSE% and no SMART). The table decides, whatever the filters are or what
	their patterns match; the filters are named only to say why. A check of nothing is not a healthy one: each reason
	makes a run that looks healthy "could not tell" (3). A row with a checked value is judged, so a run with one has
	no reason here; one with none has no problem or unknown either (a blank SMART is healthy, a blank FSUSE% unread).

	>>> nothing_to_check([['NAME', 'SMART'], ['sda', 'OK']], ['-v'])
	[]
	>>> nothing_to_check([['NAME', 'SMART']], ['-v', 'a pattern'])
	['no row is left to judge after the filters (-v, a pattern)']
	>>> nothing_to_check([['NAME', 'SMART']], [])
	['no block device is listed or shown']
	>>> nothing_to_check([['NAME', 'MOUNTPOINT'], ['sda', '/']], [])
	['-x leaves out both FSUSE% and SMART; leave one in']
	>>> nothing_to_check([['NAME', 'FSUSE%', 'SMART'], ['loop0', '', ''], ['dm-0', '', '']], [])
	['no row holds a value in FSUSE% or SMART']
	>>> nothing_to_check([['NAME', 'FSUSE%', 'SMART'], ['loop0', '', ''], ['sda', '', 'OK']], [])
	[]
	"""
	header = table[0] if table else []
	checked = [field for field in CHECK_FIELDS if field in header]
	reasons = []
	if not checked:
		reasons.append("-x leaves out both FSUSE% and SMART; leave one in")
	if len(table) == 1:
		reasons.append(f"no row is left to judge after the filters ({', '.join(filters)})" if filters
			else "no block device is listed or shown")
	elif checked and not any(row[header.index(field)] for row in table[1:] for field in checked):
		reasons.append(f"no row holds a value in {' or '.join(checked)}")
	return reasons

def cut_note(command, timeout, returncode=TIMEOUT_RETURNCODE):
	"""The stderr line for a command that did not answer in full (see CUT_WHAT), by its return code: 124 stopped by
	--timeout (or still running at the deadline), 127 not found, any other failed.

	>>> cut_note('mount', 0.5)
	'mount was stopped by -t 0.5 before it finished: mounted filesystems may be missing, or listed with no MOUNTPOINT or FSUSE%. A larger -t gives it longer.'
	>>> cut_note('lsblk', 2, 127)[:53]
	'lsblk not found (it comes with util-linux): FSTYPE of'
	>>> cut_note('mount', 2, 1)
	'mount failed (exit 1): mounted filesystems may be missing, or listed with no MOUNTPOINT or FSUSE%.'
	"""
	if returncode == TIMEOUT_RETURNCODE:
		return f"{command} was stopped by -t {timeout:g} before it finished: {CUT_WHAT[command]}. A larger -t gives it longer."
	if returncode == NOT_FOUND_RETURNCODE:
		return f"{command} not found{NOT_FOUND_HINT.get(command, '')}: {CUT_WHAT[command]}."
	return f"{command} failed (exit {returncode}): {CUT_WHAT[command]}."

def rows_to_objects(rows):
	"""Turn get_drives_info(print_bytes=True) rows into one dict per row, with
	SIZE/READ/WRITE as integer bytes and FSUSE% as an integer percent (None
	when empty, N/A, TIMEOUT or ERROR).

	>>> rows_to_objects([['NAME', 'SIZE', 'FSUSE%'], ['sda1', '1000', '35%'], ['sda2', '', 'N/A']])
	[{'NAME': 'sda1', 'SIZE': 1000, 'FSUSE%': 35}, {'NAME': 'sda2', 'SIZE': None, 'FSUSE%': None}]
	"""
	if not rows:
		return []
	objects = []
	for row in rows[1:]:
		obj = {}
		for field, value in zip(rows[0], row):
			if field in ('SIZE', 'READ', 'WRITE'):
				value = int(value) if value.isdigit() else None
			elif field == 'FSUSE%':
				value = _parse_percent(value)
			obj[field] = value
		objects.append(obj)
	return objects


def main():
	parser = argparse.ArgumentParser(description="Gather disk and partition info for block devices.",
		epilog="READ/WRITE: the first query shows each device's since-boot average (bytes / time spent on I/O, idle time left out), i.e. its typical work pattern, not a real-time rate; later watch refreshes show live rates (a device that /sys/class/block stops listing for one refresh starts over with its since-boot average when it returns).")
	parser.add_argument('-j','--json', help="Produce JSON output (list of rows, header first)", action="store_true")
	parser.add_argument('-J','--json_objects', help="Produce JSON output as a list of objects with numeric SIZE/READ/WRITE (bytes) and FSUSE%% (percent)", action="store_true")
	parser.add_argument('-b','--bytes', help="Print the SIZE column in bytes rather than in a human-readable format", action="store_true")
	parser.add_argument('-H','--si', help="Use powers of 1000 not 1024 for SIZE column", action="store_true")
	parser.add_argument('-F','-fo','--formated_only', help="Show only formated filesystems", action="store_true")
	parser.add_argument('-M','-mo','--mounted_only', help="Show only mounted filesystems", action="store_true")
	parser.add_argument('-B','-bo','--best_only', help="Show only shortest mount point for each device", action="store_true")
	parser.add_argument('-A','-ao','--active_only', help="Show only active devices (read/write activity since boot on the first query, during the last interval on later watch refreshes; a device that /sys/class/block stops listing for one refresh starts over with its since-boot average when it returns); rows with no throughput to read (macOS, -P) and mounts that fail (FSUSE%% ERROR or TIMEOUT) stay", action="store_true")
	parser.add_argument('-R','--full', help="Show full device information, do not collapse drive info when length > console length", action="store_true")
	parser.add_argument('-P','--pseudo', help="Include pseudo file systems as well (tmpfs / nfs / cifs etc.)", action="store_true")
	parser.add_argument('-o','--output', help="Specify which output columns to print.Use comma to separate columns. default: all available", default="all", type=str)
	parser.add_argument('-x','--exclude', help="Specify which output columns to exclude.Use comma to separate columns. default: none", default="", type=str)
	parser.add_argument('-t','--timeout', help="Set command timeout in seconds (default: 2; 0: no limit)", default=2, type=float)
	parser.add_argument('-w','--watch', metavar='SECONDS', type=float, default=None,
						help="Repeat output every SECONDS (watch mode). Equivalent to a trailing integer positional.")
	parser.add_argument('--check', help="Health check: print the rows that need attention, and exit 1 if one has a problem (SMART failing, FSUSE%% >= --max_use, hung mount), else 3 if one could not be checked (SMART unreadable, FSUSE%% ERROR), if nothing could be (-x leaves out FSUSE%% and SMART, or the filters leave no row, or no block device is listed, or no row holds a value in FSUSE%% or SMART: said on stderr), or if a command that can hide what is checked did not answer in full (named on stderr); when all is healthy, print nothing (-j: the header row, -J: []) and exit 0", action="store_true")
	parser.add_argument('--max_use', metavar='PCT', type=int, default=90, help="FSUSE%% at or above which --check reports a filesystem (default: 90)")
	parser.add_argument('--sudo', help="Run smartctl as root with sudo, needed for SMART on many systems: one sudo -v a refresh (with no terminal and a password sudo, one failed login); lsblk, diskutil and mount run as you", action="store_true")
	parser.add_argument('--show_zero_size_devices', help="Show devices with zero size", action="store_true")
	parser.add_argument('--show_squashfs', help="Show squashfs images on loop devices (snaps, AppImages), hidden by default", action="store_true")
	parser.add_argument('--show_empty_columns', help="Keep table columns that are empty for every row (hidden by default unless named in -o)", action="store_true")
	parser.add_argument('-D','--match_devname_only', help="Match the patterns against the device's names only, not the other cells: its path, its kernel name and the name NAME shows (/dev/sda1 and sda1; /dev/dm-0, dm-0, /dev/mapper/pve-root and pve-root)", action="store_true")
	parser.add_argument('-v','--invert_match', help="Invert the filter match", action="store_true")
	parser.add_argument('--debug', help="Print suppressed exceptions to stderr for troubleshooting", action="store_true")
	parser.add_argument('filter_patterns', nargs='*', help="Filter pattern(s) to match (e.g., sda, nvme0n1p1, btrfs). A trailing integer is treated as --watch SECONDS; append 0 to filter a number without watching.")
	parser.add_argument('-V', '--version', action='version', version=f"%(prog)s {version} @ {COMMIT_DATE} stat drives by pan@zopyr.us")
	try:
		import argcomplete
		argcomplete.autocomplete(parser,always_complete_options='long')
	except ImportError:
		pass
	args = parser.parse_args()
	# -o takes "all" in any case, as it takes the column names (1.64 read "ALL" as an unknown column).
	if args.output.strip().lower() == "all":
		args.output = "all"
	tptDict = {}
	# Prefer explicit -w/--watch; otherwise peel a trailing integer from positionals
	# (historical: `statblk sda 5` / `statblk 5`).
	if args.watch is not None:
		print_period = args.watch
	else:
		print_period = 0
		if args.filter_patterns:
			try:
				print_period = int(args.filter_patterns[-1])
				args.filter_patterns = args.filter_patterns[:-1]
			except Exception:
				pass
	if args.check:
		if print_period > 0:
			parser.error("--check runs once and can't be combined with --watch or a trailing interval")
		# Show why each row failed; -x SMART / -x FSUSE% turns that check off.
		if args.output != "all":
			named = {x.strip().upper() for x in (args.output + ',' + args.exclude).split(',')}
			args.output += ''.join(',' + field for field in CHECK_FIELDS if field not in named)
	multiCMD.set_sudo(args.sudo)
	# A terminal is redrawn in place (one write, so no flicker); piped output and JSON keep every refresh.
	redraw = print_period > 0 and sys.stdout.isatty() and not (args.json or args.json_objects)
	# A note is said again under each redrawn table only where the redraw wipes it, with stderr on a terminal too (taken
	# to be that one); anywhere else (a log, a pipe) it is said once per run.
	renote = redraw and sys.stderr is not None and sys.stderr.isatty()
	check_status = CHECK_OK
	nothing = []  # --check: why it could judge nothing (nothing_to_check)
	# The filters in use, to say why no row was left (get_drives_info drops rows by them; -D alone drops none)
	filters = [name for name, used in (('-v', args.invert_match),
		('a -D pattern' if args.match_devname_only else 'a pattern', bool(args.filter_patterns)),
		('-M', args.mounted_only), ('-F', args.formated_only), ('-A', args.active_only)) if used]
	told = set()  # the commands whose note was printed
	# --check: the checked columns a command that did not answer in full (stopped by --timeout, not found or failed) can
	# hide. A filter drops a row only on a value that was read (get_drives_info), so such a command hides a check only
	# where its answer is the check's input: mount lists the mounted filesystems (their FSUSE%, and with -M the rows),
	# and a pattern (not -D) matches any cell it fills.
	patterns = bool(args.filter_patterns) and not args.match_devname_only
	def cut_hides(command):
		if patterns or (command == 'mount' and args.mounted_only):
			return set(CHECK_FIELDS)
		return {'FSUSE%'} if command == 'mount' else set()
	try:
		while True:
			unanswered = {}
			results = get_drives_info(print_bytes = args.bytes or args.json_objects, use_1024 = not args.si, 
								mounted_only=args.mounted_only, best_only=args.best_only, 
								formated_only=args.formated_only, show_zero_size_devices=args.show_zero_size_devices,
								show_squashfs=args.show_squashfs,
								pseudo=args.pseudo,tptDict=tptDict,full=args.full,active_only=args.active_only,
								output=args.output,exclude=args.exclude,
								filter_patterns=args.filter_patterns,invert_match=args.invert_match,match_devname_only=args.match_devname_only,
								timeout=args.timeout,debug=args.debug,unanswered=unanswered,
								)
			if args.check:
				read = results  # the table the check judges: results is reduced to the rows to report
				results, check_status = check_rows(results, args.max_use)
				nothing = nothing_to_check(read, filters)
				if check_status == CHECK_OK:
					# A run that could judge nothing, or a command that can hide what --check reads, makes the run unknown;
					# any other command stays quiet on exit 0.
					if nothing or any(cut_hides(command).intersection(read[0] if read else []) for command in unanswered):
						check_status = CHECK_UNKNOWN
					else:
						unanswered = {}
			if args.json_objects:
				import json
				# Watch mode streams NDJSON: one compact document per refresh.
				print(json.dumps(rows_to_objects(results), indent=None if print_period > 0 else 1),flush=True)
			elif args.json:
				import json
				print(json.dumps(results, indent=None if print_period > 0 else 1),flush=True)
			elif not args.check or len(results) > 1:
				# Hide all-empty columns only for the default column set: an explicit
				# -o asked for them, and JSON keeps a stable schema for scripts.
				if args.output == "all" and not args.show_empty_columns:
					results = drop_empty_columns(results)
				# JSON output is already escaped by json.dumps; the table is not.
				safe_rows = [[printable(str(value)) for value in row] for row in results]
				table = multiCMD.pretty_format_table(safe_rows,full=args.full)
				if print_period > 0:
					header = f"Every {print_period:g}s on {socket.gethostname()}: {time.strftime('%Y-%m-%d %H:%M:%S')}"
					clear = '\033[H\033[J' if redraw else ''
					table = f"{clear}{header}\n{table}"
				print(table,flush=True)
			if sys.stderr is not None:
				for reason in nothing:
					print(f"Nothing was checked: {reason}.", file=sys.stderr, flush=True)
				for command, returncode in unanswered.items():
					if command not in told:
						print(cut_note(command, args.timeout, returncode), file=sys.stderr, flush=True)
						if not renote:
							told.add(command)  # once per run, unless the next redraw wipes it
			if print_period <= 0:
				break
			time.sleep(print_period)
			# Devices named by filter patterns stay on screen even while idle.
			if not args.filter_patterns:
				args.active_only = True
	except KeyboardInterrupt:
		return 130
	except BrokenPipeError:
		# Reader went away (e.g. `statblk 1 | head`). Point stdout at devnull so the
		# interpreter's exit-time flush doesn't raise a second BrokenPipeError.
		try:
			devnull = os.open(os.devnull, os.O_WRONLY)
			os.dup2(devnull, sys.stdout.fileno())
		except (OSError, ValueError):
			pass
		return EXIT_PIPE_CLOSED
	# --check: silent exit 0 when healthy, so cron only mails on problems.
	return check_status or None


if __name__ == "__main__":
	if len(sys.argv) > 1 and sys.argv[1] == '--doctest':
		import doctest
		sys.argv.pop(1)
		result = doctest.testmod(optionflags=doctest.NORMALIZE_WHITESPACE)
		sys.exit(0 if result.failed == 0 else 1)
	sys.exit(main())