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
import functools
import os
import re
import shutil
import signal
import socket
import stat
import sys
import _thread
import time
import traceback
from collections import defaultdict, namedtuple

try:
	import multiCMD  # type: ignore
	if tuple(int(x) for x in multiCMD.version.split('.')) < (1, 85):
		raise ImportError('multiCMD too old')
except Exception:
	import sys,types,base64,zlib   # noqa: E401
	multiCMD = types.ModuleType("multiCMD")
	sys.modules["multiCMD"] = multiCMD
	_SRC_B85=r'''
GhUEUl[%;VZ68pHI"hM$X1B4"#h#MR[f[POj-!DBg9N#c-23DY_4aCr_O)P#"DM!jCVIL,c9=PohDa+(fU%tSP)W]&!0FLe]6B:I9*>lQNJrgTN/YprN
ukK_jl;8Hp,JPTpD16=X82*R,JRR/QRa^p>qNDA3#XD&(W0gH7Di.!+^[[5q/i'b<r%,Df[&sD`@/lpbLo##iW#rp\XLjB7<C[t>t+?R[N)I4b@k3Mb:
G+u//8n$e*I27?*Eg5<90CP+oJErn6r`KB9uK#^/urLUT>l<ijOZQ5PSZP?Y@c$3?2TH_pQ*9A3%Eu((2Osntbl8aa=CH2q$0]kASX@doXlqR/[*\d91
Lu>\B%Di^&:cpXuj&Y,D)314L3)M7R&J_qCD@/Z-E#<mc[$/6Beb^:F[LBg,aNnADc@ZWc5*$;@5Fm34',o%P3]@B_Q3HuV.bV+&"`\%@+AfZ?=9ZGjs
JU`X7cWhF_g?(B/@hRmN_k-G?o,4H+<e";ZXVD"!Z3(SOCpu_54jOb!6Na4t],A]^c$(e=#Jf!`QG.:cYe5&j8pNOO>RZkU50eA3:5ToU/mI.d_)el<;
Os]bL3&l3VlKBdInbh`-nb5-BhmBulXaS@)>gI"9*J,\.Ed-D3s6#T@@iEM9c]<QJlCe&.d<FPs=daehr+(m73"):U'/n8\hE4$tjmXgLo7pkE!ALYmq
(rKWoCIFXs0qUk_4V[_?Pmn]r8h^-m-Uj,dAB(P0Cr2kPdb'Ub4B_DXT0RRadaEcpd9'\MK9<j367jlR*WE][_>3^blV0\#QoC"I!Bu,r:T$,o\efla`
4jU_=p_IS\r2rL9@&\I;tFaIX_!3_FWLs\]RDr5K.q2LX0m7%o^]8r&C2^=X-'j9jaN_*rR75fq&YVZR#&Wo-427Yl4AXI!]pTE-M_Rs5rD0lO#&4&Zi
PtrkmdRV8%BV-LoPdDdT(V*P?\a8PmTG.[hFXiU@uC<@\/ULf1Y9DMrS7D!B2,!(#P8*rYa-kk1VkiR8lt4T,qdqt]T+"Y8_M=:>54!`a=X`q%dETAVJ
/Q#`gHg/)#Mil@DEq2F$G(YNPCR?%H?lgrek7L+V/rV6k*)YWn+(&YJCRT?g]"4EE6n'UZ.paEBd3r8*Ngbh$?9t/DL.W*#cN3CjNigj?hOPtt]-O7CS
jn_<B@?_2t:Bp!gpW;rQQH;D'K1CdUidp#sa5?L=qdc4X<WRgS88l54ch\HSq>54!J!gi$`F>:>JdXg5UMbn_lK(!*bMheC$\74?fLQk-&7kJ6P200j4
1C/f/llJTe*WVN&F%!F?;FW_Zl)65Lt/_-1/IagSH20u-GNfWT?mEg7puoY^hk4XmXG=UNjFT:+dcpgH10jKLZ=G,E$)C5qd:$;B]9'cd7Va7LZlENFf
DB-==pl0H9(R"@0!^n,Q+Fjo5XKYcFj$k#Q?"U4Q/ZJ!^Id>PM0^7S^5ej5aVGi4p#g?IgAO!_o/)`cQ8F>6$_pILq!_sJrAH_;G3GOF5/^e0eK<Zjt^
-l"'FD6\-6]%@<36#>I_'mi:@3Y'd.Ihh?d!oG[+e[In0eo(5*82&K&S8d&3r^%2YESL4U@nm&T@k-Y!ZjpY.mH:Qf^=KIr3m0Orcf*r@+i4)VoVF2V4
&$i9W_KFlG1H5Fs-#^ne+YC<"FB4D-$]KLb,04@5?05mu;`@^;qS9VrgbMm*=`-r?/QGX^=6LU2^KDe>8s"`Vf0Z$tmWt[(bi-0]UBGPp")A?A84F6oJ
jb'YZS4f^uJl]amkp+o;Wa`gADm?U\aCg$eZV_KK;5N.O?sY(iNV)T(O"$0Jj6&'kP<2,mcH_H1,Q%/pm6-Uo[4t3B!RlSC:\4<`MYn$(Zt"V*m_8=61
L,pBeB@/6A0g"O+21Pj%<``+o'9rrZf@SWD$(OV='Z.P9"mpH!;Ni+n9!:6^]oKI^:!&SOl%3+nleAE-)B]l!;h/W9)8Yg$@pX09N7SLo*'>/]`UK_,%
kP"!i.CqV9o*>$8!j&0e7O4!u1@AA7N7"FKrE"hJ$l`'Hu,oo`H=I3>'Y!SH+EYKT\)q&Q#$eeh\4RJ"WJB/;HJJN,S<(3qeY8%0Bn0ksmXj_^P!`AEB
:P^s<F!q8=qL$j/<-n.LJU(J'."08'[-G'A-B!<P-lGJZ$=:5A84L,IM*V%,Xl_KVF@L0K4NNP?\V<52obkrYQSS]1r61PEKA^;F\:G?r`d4",N.Oo?l
4$TMUsDRgn@jHedC9!M3]'(,BIP980T@L`*iC^J<gWKQI.DBm6rml8ki\V`[>hr-*R'DRADGGauZ]0n;GC6Emrh]O.m`a&S4IG-=tlan^`A=:!@8;F_;
CBhY6aY*#/_8Ue;ldAesN7Yl,!ZNR'F2pph:iB1OWS8q#n*f$R-u=*$j_C'\':O!XGf;L@+,%L71:.,TKJVM524W)m2"7CraYYYO!BmG?aa*^N1umP7j
q%_fl0c8Y8Nf&`AOY%>lq6^RD__HA55'T?;D%Y"I,`sZWV\C+Klt+^HTchrmG?o7"Ftf^afah"QQmm^l.4S!+*`"oT@`[7QHE[3Z'^fcgI"#gf[MOm)C
_.F,5<!bC,>BicYqgTC)Zm3"WTqN!PVrm@LY:.KP_01i">n\J"GgZb#6k+A%Wjojb8K1>>C#+TL9R^6^d*/?oX\Y$t0$/kGnXoP<L[`b<.<5>Z#%`p_Q
010-WRW+H@"AoDcJK1]/7HDt/2]:[92l1@Ea;#uh[;<=r7G8Mq)[&kNh#<$3-KoH^\1(ZXl.lV,]LW&'#)j97&0kV";k3sknKD2hanjHgOZq1S`fK(L=
N?VZi'-1\*k#Q;gq6k<XHL(@noHb]m6Bi##Cbbj't^nKEI/sfPpW$%bM2/HVJ%1/:B6BI'h)1hpoE!V_$1l^HT^tj47lS,QD.>l5J:RU]di._[ZVP/_g
DS]tt8`9[,XChfc+t5(l&0-(K%G'Hr5\`%p?95\W9ro*b[9l7AHFLq5mGS=_FK*Y5Q+i3>k>DGp:fQ9pf@ZDU.JgY#B%.?]L>Ff9Mtt>A#,EN+.PU.BE
-Hn+L2^N.r/4cD_@e$-(OoqqV\YN$d@4RY&t1<&MN\WHkAZ"U'%?8HDoOJM,$@;UO^N4l'$5gFp@TD;F?[l<6.hE,:r1Bk:edBo4YT2-36*Q_BoJ&rdZ
@]'23K-.'WE(SEbgR#@?jWP:@'18"Ys`-&@rGh#r_iUD.+\/A8rS^ijt-Ai;)p5aVcHQ2R5cTZ>4U@@?b&0'3r_u,%X>\MFXfLJLg:\5S2mPksuW^aiC
P@fGtE6rlQ/\)T"4VQJHekf+.n*8/W2if*qB6X#7+`2mZdm0"f`sZh,`:,+08#m2.4>[kkFP%#UZ3Va*\IJ6>r<!,V9;c0$U[7r9cdVl3UVc*[;6,--d
j%a'cJg?P$?*hf5E3GdFFA]q:D=e%@S9AlFU4G;CT0g4jeh'p0)6@toFKSY4d^l*T!OuK<FT%%4XB\8i;Lc7%qRZE"^#N6nc:gCmm9X6oR.>(t)dX/,1
&T&2AoW3n,GR@G`U])CQ,6^d_ItE=:$E)g.\-Q(&(]aVFPh8/Jj$X%I2T+:hM?o6Qe9[V*KTRFi(n_-r<u%2+eoIJ78N=tFit_d@q5)u2_\)6e#08bZ"
Y9LYD^]r&"MZ!eNHs"k0u-`ipG#C,W$8$2ApYaZW8[jJ72;Q]E6DASO^/U=W2c[d57GI-G>hZnif8h,6G?Y59s_r62mS#$%R1)em0"5lJ0WU*WST7.MG
H*O*)`Q7c#YY,$-AW$r%MAf9G:Z#1$,5@Hs_a=)`^3_)h)I3@5<AeJ!c*A=tcjqC<(6n5!p5J"1;Ph]MBgf)jdt3p!_KnD"tfQiaSb'.7:3i(i+B4Sf-
Fh>W`hoq(se]r?j6;VkgJZM<>)Mk'_,,]9V6rV%Zm(LG1_$cfD'e-7d-qf\Yt=*"G;Yn_k\2jo`8(HjB:g"H7rRN3K\s2O'Zn;K.e'g]jJ,$Q_A,;</E
7/Di:Cj3\h`Jf.,oG2sm!<H17Q+.<N3ap6:V0YmNsaU@kmY(!0l,1PW?0BNY]7*l?W;";*N)5PL$kUIOb;fqJ,k6Lm#a\ns,i?(C%+G:_(qG:aoHsiML
2M@?1mNR:lJ`KZol'\_hd#5P=9S^)]:'i2aWBV*4+aH)\).#umq\V'K;`[9sq0J@*9liDNBK@eO8L5WAdR4]fg#>n;p_)mLQ]BWI,:IR+5g8Q9!Y4LX"
".C]0aZ!pcfI\^=No&R!?0!+)\rd<0OA[$f$Lg0$-,anPclQB;?p,EH'Cf%qpZI3&U*7fCfp:KG"CU-4q=UIP=/\MEWqT/55:)ko;,6l`."o<6CY8mJL
V9-W,YW6rW"JLGt+2DWnSJXLQ<l^eRZ6DXt7#]mV[olCK]H<]n5>,$(B,$2N9N*cA6<g@S-h6!-0KpKnE)H,ahtPIPSX-YpKRHDd[DnOV!kWQ:9rPAG=
Ba*aOhT1QOQ`q"b'>^Q1N\JlL*$c./m"G>u\4(rK6&4;MSg>`Y4m3)-VZ*-b+YWcL;N:qmlgem]=mo6iJMPZesKK0oX___QcO&cFqQA;]<p[8a1W_OW^
+Mm.:K7,:%G!#4@E29A'N[":#V6Ik&r(CGGV/3'@6>)i5B`/b:*d%K\)OqS$[0+^Y(J3$HMo'@_qLDHi;F0k0NU(^Jml7h@m0E!5A]La,^@`;(:e:_`^
\ek<PI(DhGq+,S>aTo[WoB.pD1A[5MSSb<j0t]mYD91:*6V#iS;oq*?[Am?"l`;LhQPN/lcKd]/_PXgRqAR8BhD;;:5^F7<nSM`GV[e)F((4E@9697(@
4sr.,$20sSJXCA^daeqB9PN.hWCQ/8ulZ<fYc.ICMT/tYZ%K;5\S)P9T9kq(%"+MA*fBa$03'D97$AgUGMd4==*!(JSN#B=A3@DnZUSR'hTV\b:IU(G*
n;8j%g?o&-rMNO]Y%%9-forGOWLjr[s\Rc5.Z33ge6*/5(GU_.57IY3.W]^ug(^5sTS`rH".K:]'YFpik%kdT<bcJU(L2JX6&?W?U+p>QASam8I]\a.j
_P;#Ocgl4[boDPN**C`\75TgDD$5"0\>iL84SLX0<I^.J@RgS6R2e$=_#s8(g<bJQ8Wr2:9XXS___gXl3paaA[&OeF57)8]$\*iXaLq/ko&drlH?$L*q
3i^.K5"0<H<!@h=U(CS\s"-LYGO-ZP>3IO-m$qUKgSPCZ1_MtfGR&oEm(5ShhV,7=05-9Pi9-00XnYK3H7bN-5/TA=A)duQb6G4Ehhf%mja/,pc%LSOd
.YO<F$AY?2PDSOq>`u':EdW)IaE:2JCO!B2IRpTY"8'r48Wq2;%]JaWZ\bkilBKo"<?e.=`'RV+GT]D"l6V<8@_2Y?WNs./LY_LUXuu*W`'`dt[e&03q
r!e%K?!NBFuDDZOMRLj>\Tbq_X9Z*Dmb=X.lb$am<2\UUcWt+7<>0j[Y02TrEOV#Y-R:kV:49H0;J>bc:U]ker#9JU-n#,4[bUUK@pRt?<Y[4T9N*g4@
$AcR`qR>:4$St#*Vh_>!N8\_Nl5[`,[b92c!=T5P;*n@BFJ=lS%B;Re0[P]b%"3=)p!"q+"2%"C:jSGlYkR?OoEE^eNm?$jcq]_C=QZ+!ClZB%NE>K\)
?W9?de(<KDS3gY2Q0[]3JBMn@N`H*kJTeC>[-Np;e\R;=@I;VZl"A3o*\c/.93$:'1_dT?)_W!C<#CcO\s_U$fdk$(q31.nV3n%,F'[$0hJEb'=UZlPO
GrpADqcAK'8>?"b,Pl&NQ%Ai9_hVjsf:nKbeh*f?'\:&#dLM;A!G;d0&3[=Hk6$Pq!G^a:84esm6h\if9&%Cf['WYCS_8]X'=jig:3Dmq$c>"Vc.W7mc
`J$dPbTCD>JX2P[Mj)8GkrC.(dJAu7,gqiCLYPliRJZnD&4%2!=jJ-=<?k"D:(nD.@Fus+368rX,R&J5>%Am<)o6jPg*OCHB]mrm%.IOO2./IP_b'tdR
/Gb.%,h/m+ie\TP'$%7MWTO&550;o7a`DT%]Rf+]WODjp@VG#dMXg>H9JP622lgbQ,]:m;\WDu;99IZ9[p<]o;QP*=aU8>I92#e'T+KP!T/)aJ"Ps4e8
iPiA6ou#WB3eMePi84Uo\WJQ%7!H8Y(HXN\HSkrcN'+XPdX+(I"b_@;C*L#:Vs$9ghs3W`i-0l0>q;%=>NWH3Z0W&*4CT18/H/;J+,i.9[sLe!E)!R#/
PRf3kh*"q7i:7\f7,.i%C<.2(;$)UR]*ipE]2%V`tKK(%?9/50>qP!`Ml,6^dtf`G%Q$*h5J')JA:1;C%g&j7_`,QgB0%)ekL]lOd*&\?Ds09)Vd$reP
MgSpPVH!75X@pMB"eT!DXdi&5YcW&es%U/]iGa1o(k4)2i7I%p6&esiW/VA86h=!h$21D^a<Yj,ASJmHX[a`66]p(.QSILBnh+c(aU(m&'8+!k6r&4-&
p<J]e]XQmag/7C.G>W`Sh(eaPNfh%1X,)h\,#TV(Hh`N/8A?'!\N40&i.\B3Udoh)$1.WI]fq/PqX,3hb^^[V_VY3&`b`00ZjS'CM:0Me`XjBbd<.E]V
)#6lq$BT4$=JB%?A*A*n0F%rV9PKK4p%hH@NZUb7@uX%40.c%gm-s9WDIl-Ok2_/ZpI]eRc4(JfR1t4P:(X#+q<9[eZ<Xg*AG1l%+((Fo=]Oh8QH83I'
Zpnb+Xs6jjb):(caEP"BQS_*:Nkc*P\6W4dhnm=L_sl^I.nu#q;PKH[i<GVdioq7A/7fFZbP_P7\tE53u,Gc1seP;a!OFP8B<Cd^7eU,4%Fga/@!`>5\
m&)%gTZBY@[1/\X+)7nL1F"IA3[k]nnT^6dH%r^NbmfMdZq3[;9?8=Y%PIUF0C&WXfL>.rAYD"<V!QbIGaR[T>0Ck0<VnoX51>un9D5G6EX;e.LbRetj
o>-]Q0([jX^]Qpj<Z[#*<W5->7V*-<$K$?FC#X+s!)43i2\m[!G*Oq*>2]^J&=XmUd4o9TDg<1eeiT&(>i!sO#=O8aW$81?'1YCH7<[i-+LonhLQLC,^
GA38sSeXokMsj^uA_30S?+9-(RAqaB6%#q@W[]"!gUl!%XIB?9ZF"JqpQP`G-,c!cQ(?CW3<,c@S+Zm1g$S\-1l+aZU1f1,/$`3%R;TRbO>Y'!Wp#7r,
"kNBM1Fg]k[pbNkVd,I>#9F.:TPR$<gd'V6cnFJ-u]GhE=Ud4AkllJX@6\>eL\;\1K>T]k0outo(KI\8%B]i%G;b=V7o\#FXW:4Uo0dNb'&)IEXs9Z!7
02/WKGkYQI8QS@1KBt85EA?;mc$DF,9RL)4gu!P*A_&8.(L(h:de(iXVM^Qcj)Y1f@\Nde0I`]D2&&K^,pN_*m6HUe/-60H+8\MHh]"!$Ff>Ka7tMUYR
;!bGE^LB8OcG*S.(PojWllPcD0.!`m]\X"4S"X-M67fh8$eZg\Xnf%oXP`akHrX$t:=fm;,/[?7%DbW7ptS(NT^,-,]V7b8F9&Q:0a8PBci>=AZp,OZG
oJ99gfSc80klP1-$,o;[g&[<&#"u?2u3m(+>V)<Gns*R57^n\=W`qFBcjem0a/tgU"K5I.0I3cXf2Vj@n;B2I7AcrsR)I(a*d9L$.>nV#0(Q0T2n,W2h
nLd<@UmT^oWZi=G6(,OE8=L6JE.g6^cY*D-@]IB!Q0PZS)Qtk+A@9Jr&63%bT@'#C0@IEG>f.K?WX7\\m$+Zej7CqV.\CsWW3ch4ab1HpS<C9tN7pO>g
!Go6*RohOLUYoTVHQbs,'+o=+fO@=C$F7/oNNDH[I]h^26E1XH7VGJ3DEG[o]?d`O'!_t+M$)5rUMd^W_+i8cl*aEQ'AA%KC$Kb)8-8M0nl_Bpd+[n2T
dk5+]6$akrACIoBG1"l,J:l]jKWJYU-<ahi1jr6$.=s%9`>@cjj%[Z8WWtXR<$j<1L%UWS@1Q<C@6d\NC<8StMG7,0r`_KAp6PS[>6P25.eK>9V%N1Fp
JqGh*HY.EWYD7.@;#g0mRY:MZQYE*pZo;L$813SiXmMgb8@OAs$AT=P-TNOJ''ThhB7O3ieSc0R,fp(Y8L&#WSP]Bm"SA>1a_X2:T3>"X*T_*YPhGdHm
=4qq\4E\bakdWdf"h'TdOX,MYrA+549XL0r*Hr-4Lk'ROj,NhV!Et<Oi6G+.q'/n^7E?enFO/VEC\_kNs>on4X+RB"$I^d<5N>0<$/D0<DKDDfKK,e"l
^d?$SP?_"Fh,LfCZnnS.4t*gP1A@d%6"HfWKnGBPWtt4AAM>?4_!Ec?.f7"&UhFno(KBh?&]O&>g1DeQ`DK>NA<TL`f\ppl2+.nS]V%TEpn%OrG&NI4P
?iq8Sc8po8YeCL$h8k!^Dh'BIan<c:B3SF?pNpQZT,$d>?7Vp*9`S\P<heY#WZiP;'3(54a$0UG)gXtF0L38EC"WP0Q<rt%1gau6X[0>fSYK<k,9"sB\
&Cf01_gL!_bMbq(K$HoO^K"j'l=?*B$R#B!j-S4QC@]%K+;7oDtmR[3ngP-.$oAFi::T-'.=ir]YdO1(OT!#Y.tfI$>B.B"(lL@*>)5E]FBE];pAV6ql
Wb(^esk28Tl[VF,-m"p5<WaDsqld]=(f\R1%M8=mtS,TUqLbdaSG+Z'2$)*EjZ@C*#n94SR*E89/9@!f/KO4PV^@cBEL"l/?<C9XCo^3kBUQN$mEc&:&
HgG[3"W4A!!Y64c$G%'O]daf[Ud>m?PhIY@a.;SN0A!!B,SQ*m?[;nd2>TX\QI'(eK7=FX#O7ap-!IqeO[(c-7424=$$k-r`@d8Nk1@2+U'KUZ"H-E(3
5\M>09%6I*kN6f?J7*UqeuQ8ZlF.0]&sgjA6Or-Sc!":RL5KkGQ#,f[og(VQa$*+[IrW)P;r&)ZFF2*lk,Xcu8JHGo8LB%gUT=(S?,B.Z7_IphhgGCqP
Ab94&]]Bc3gaGhA_`L%gmTb`W#?he@_VFFD&5Y&".3*>5c7@7FQ<1Q]Z1SN1p'\aX#+0E@G%2U;WsOVN_0be\u)"?lm0"&7=dqRotc#uPq=6Og41GK42
54[ZSno[CGpuMa#kiEeO%YIc#2-QM*q(ld*R?i7KRk8M]#,Zd/NT(%t(;!7<W0,X!SX%o`,^+82sZRl;":WdVEfb9dXPQkls#2`^D^5$bI>*%YrQHW1*
+DUit^-/C[\6=Xo]A4mQ9o^d2@)D:)WPcHp9(lkP%_F?r=!$&u4tI"$qp\JqmAL+J]0jLAPP`6hd.?>_?':V&*,?HQnk>,;;[PpH+Q%a+f4:XuqPl3#3
HeXKmAZglL>BeF]*Z#j5c4sOF5Vhn;+"n88Hl6Bt=nQcr4_uT5;a>'X;(XHn(#qDc$Z_K(]lkqG)4-ck\8uL^NhI]VYUOc?6=V1\]@&PS<_:B41%B2'a
MB-N:8$nUr>#9P[-&4([^9WtOi?;9*AC3MDV5q/^k?c!Ma\4;_7nGA"q;p-62RENt\3j=[<mptr8%YQNah]aDN%X`;&pc6L(OlWaY.aigs0B,hgY6YT^
]*ZU]h<\:G/)bCJ1&h\:JC*#SoqgDmJb^EpF`#TmjRS?9&g''VeS_X_6n;/SbNi[N)\=0GE>OCJDoO:/aUG#OoA:Zo9if8/k3`mQFMd4c!ueqQ7VbY?Z
[a3(]5d]"dAnagIXFBEs#0`[/iB@!I,f&.#_-BAN<&F<XoKe0WaL?TNuZ)-gaY3gnVq@;fe\e(DDXr<<B\]]ZL8BMJtQJ2ck@YL"8#<0%KQ)(gX*'Mm1
Y+FIoSX>)#f!RfF1lZ78g,<24cM0P1V07&YbT/40LP::[I%>_p3S&=O:r'*ic/Nt45,bN\q63;&N:ih!eucc4\-72:\cYJsaDP*7GVluqM[jMQ&IcGtA
j*F<*3LN,7@;jL1XZs\o3c$X-g-[4d?>q5YNV@JG<j35DmOYT@2UB=63de<7Tfc1OtE:@PMgO@d*2(_;VW7Cj$gc:=YX_nu")X5AuZh3>!oYoeR_4.4O
B.%Um'n?#Da.nuVOh;[o$_Kk\$K.,76U(E`ARrjVMp<4UB@$4,<>`gE-n6+o),G$&BN(p8!:=;Ws%>9!Xpk,T#ful+$J<L4J]7mBhH=,1BF8?3[B6bK@
)o_8f2a6IEaVPsC['Gj@#M1)L%Bo/pf_29kmA>0V<Hc^XE97Blk\>k-6;1jJ?3D-l=3s$E[$m=NDO9s;El6RnQVVX%\O/NR_E)pReC14e3Fbj$g^MO^"
%H/=?+/C]qX^WLp!0`P`+MF/3rCJOk>`$jOpu4JWZ"X2pektN,l1[2'<.G(bncXpsH\j0!iL8%d5mfd8LH,=%#\S.Ub_rJp`HS!HePZ_L?^eH;UVeh,U
t4Ed2sI@4.<6?2I!&6.tOc>j5^q8j[9IA1B512aC=EZUX\_Z2*0e3jA,k\,X@n:GQBlOk9F.Q%>'#\lK+i>NaW56@Op.o*Y-;Y&-E_4/u[c,b0BI>iF+
\oX,]d?P`X-V6qCV+nm@bS3o(j?6$Oo4(VYBgo:u?O0fdSeS)<>m=T@7*OA%g2cT+>q"."f9I`TeULf9K3qm$#<bo"'Y#$0^-#&JkI7U7Ec(t5\@AfN\
"<7/QD#H54(;#e0O%!u,fX5$t't]'Qn>+&+GSmJaB)C1Xec/Ig@s(S9WF2m9=%ZNH"[_LV!iJL.\pnHtG1M78T_.A]\4RPS*[E&$(O`d,\k(H\4ABrtP
;H:\^UgAmr<lXBmF=Wd=TSr<-ZiME*mIW?,E^tKjqVEtAqa#^j\B^Ul:=s91B5-X>(N)ohJd?h3["d@4c#A=0t0n;O$T$o>Q]EPh"U>.e/oO:b:"V*dr
G)1[[p7mW7;>GO=Al9\M]nr9m>;.N?X*<S#XoarW7d@rZKYX`"2\H-!-]M(H>h>6\KjI7nKa#,C;[Gd>=<X:Kd7r>J.B?lc`qth2nP>3uh-^o4)Pu0+N
JUr:]6q8<#N.5&%rjG:Y>0FXV!_h`#AZn!L0Dq^MW^A[K0CqQG5-9URAB5!qX-@VjO/s'^9lR]2sq2?]ki4g$JL5&"X3:IEZ5fip6<XuW?%&*Qh[pj['
0*s$4\U!nIe/C3o!/+^56GrH9f4n$67#0LW5Blk4-]SkXQ3q@VDKcK_A9E<KCNl[=uZf.XgR]e8;q4_>n)nJJ'mT<jUX.ln-(n)S&1Do@4M0:^?46k3K
Se1!@3+=GYGCu(8fU5OU.7PRS2?YM7ifnDH&j,Hqa#bYXah>Zu&IWO?%CK<oRL>Y[UgN+Qr76u@InoO[aH,\<1D,Tk_Wu/#C>*Obl;V9P$dH(DBT`i?2
F=lIJ/HB1W7T\/]p??$PcBT<'HQgS&QgnaR[8I?D^*W*d)$a*Ft3(@"IpO)]m>/(9;KRAcKj,L#lh7J3SbESN-!68d+H+FIQuJ9:W`!ZnReIM1cD@`=>
'&I5NFm)6[<`Q>aBLGCsF=(mOR*9$LQB@MCAT3bSZ`PGjo+3AV:PO1:?6%*#^1*o/7]T%<L!1T4Hb.%';Xj/X,d/<\:9Wjir10)joO*!@Rd<0IFDUn*Z
COpO)_<-qZP365pe!f;FXEnfkpX?/OB-Rs&rClrm#0<L)3fBAh^(<P^loE2ObU:(;B>O`IacE4FBG7nn^3hAnrKITP<Ge@D<7f[+<HUCZq\VK/)5\>j@
]X-7fImV"2kWn3OP)0$EOm;tQB\h_,H(p.(>h&IPc,[Wu9'?aM]VY&R?7-hsfl(bIQj/4O97oh3hR^gJ[aM1pdqP:S'XK17YEc4)0i$cTjpgdea`n5]?
_qZ(o=WO@@\59bHDMVE@&Q2P%Hi)]JrRFtF^AdhqmVf_pI/E<?qq\H`Zkgh\G5nK>POEhp]t<BSn*Uhf]=>W4NS'q+kLs!=hHS6mGSr%'21t,$of\@>@
tQ49E^@W#74g4"7C(/$pk0?lhY<f0R!@:mP'<;r9sLGFo^OSR09@gWZC+WXHHr=L]_@Y]"'Us%Db9?#Q+[I>J7Rl`1!kq)QuY7#bf=;7Q9N4-hW<5Ni\
JjaHU_LM.-bU)<*ml5n(%lis8:/s?;hJ[8RdJ6G#?r2\-hLa0h"\LhE\;RpY;@^C6OXg_/rA?2'^aO='\<:cfrHJJQ/XAp9YEkV_G[tg(!U"j,;bR6RQ
1,:8d]+=V-,%c2bh".%9>&NW;"?mK6tl#5BYsJZ\2c=)Z:K>%0+$1j*Jf159>@EDk,86A[ffmHmD)GLZ$\!MCp#BpL>1LEJD,8#O_mq94AtUqNLRP*R7
h!Jj3jlO%m[En[256$9b9F]*5b3P$90*6BFa95Z"L]K,&&mM%$j0@kF%%/iYiOegV%@&>:7mJ[Tj&cQhCntf]MNo_L'#9c.#SBX3S+L"g/Ga3>tb[TqR
2"X>.7E$`-JPp&geUI0,2XK1,!j6\%iLZZX,Y^K46Y#L(J\J6_=u!q4JS5)6/O8-2Fl@=FLMa`Wed^(=L9T]LT[\baS_/n4iFX34Fp"jIhUo./b9Yu:@
Q`2.V:G!U_p>=(MUH\Ck#L'gr;GR7(gZ+P_*W&#nQ[e=js]IuX`*P6Z8rr'eY$L[](R^c^pR^7flU5\/^Kp^TI0)jk7*b#X["Xbc7_V%dp6B?m;]Of69
Z:PG^&8q]hQ])SM?1$U$fT/mD-l6EdD`KIP;ciFt.ZAku]*`g^U^_;3CTFr\(Z[,5"c$b>msgXkQn,85Db@1WjR7+'aSO2B)l?6?UdqN`7tW4&,<0[O,
&diegW8HAH<=e=rO:(p-$Wq'`ET5%eYu3F0)lO)IB%A`(\2g%%gC&F2&!fA6l]1DubJD2b]-@*bT*#Im^6=);_+c<ukWUI#B81#3:cS,&X2r[=Yae5^/
3pf&1i3og`PM8g#-;-Apj/<jIk>DZ0f*Wu_tV'LO31j1?1ULL#YLGlBTZLtTb;jT6Pf30.4Th-Fu.5rkCCDWVSR\$9XCq@30aVj)`V_F*cZ!*Z]EJe1+
HOeK/SRKi2.[?_TbG5t<8<ooH`?bEWK'#0YI=Ch*Ue9BALNiO420lPq1o%pA!WW]J`q^*(Z$F_LVZt(I@?;=h@jKeo&iPOIfSsjhLm9I?"DRU/Y$2g"8
^lRu0@n4G<)Lam$0dXl!c@R/>EKRVB)Be1G%qsjh"KOP[IO?-&T&1o<UZ`FU[%`a,#`.6Xu9Wc9l,T&Xh%oL68bP1jI5E<ZO@\(TuRQr#7Z^+Fb.I4h;
K,u=;U%M`1&_3(gaXu%j[n03n:AP,D,o@LtE@Ue)C04<AC_PKe6uni''--KX2V'gm>3$8XCd4+pr0:)3ddW8rce<8B4jf>3:anHs*8/AX3L*I5.o-!8F
M92><.'+`qTqX7Ne`k!G?R#ToFQqlh>,!sih4DOgab0"VXb\_a`109$SPc'nicT8[B_.11%GUK'_FMg<^fF^$-^em=?CEY2&eaIi@c_/GP;U@OfS\t/L
fM8Cm=l><.6S3B/$q0bXGi4[-PI6B*TjntuHBQ<V=At#H#E=hj(rBZK*fZrZTe[/T9dE05hmuNK)s!7P]0@6hXs"jTEWDZ^`%&B/S6L8C#'1NgM^.oC1
a=qG[DSW'<*W2H,nGM42P959J\ll**D(.2&4FVjuM69H8rV?8Y_rR:^7jjfI^/!Bff=<bTcGRgV_COL=A.n,D9jp_Hnk_#jj&"VVmpj!/0X</eLAXkiF
$(fI)KGBq?MuFm7BXB:/",B_GM=FT<o[GScNI^"6T_p0Xlsr]q)58YCWG1-)7fu93k!NcN9>2)_M5DO5b(m\:>(]ZgWseFLLktfNZ2d\/&Yc`]$q?C$T
&!eU`OOpE0OVNUU;T&(XJn>VDXo&"6[o!K<8'Mr$fW5b,ru;GL435L(5qU,nS23GJ.p$f./N',L$ma8bITYWiDhS=Xlj7PN3P'N*^GuR`cnAX'!RY"b1
i`16d^`E]?^0k3o<tH;E+(imIqJ?e:p3nld."*'kK,cfR1:Fu4%IUGD9)1H&3?%1H!H"]2ooKfVm]A:<1Z&tc;9:+"P]7.**2Y8EI:d30ET?l'A\gt=I
=H6tn(Q;jhsXGR\<)\OoJ)oWMJUa/+*WR=sB'`(a&g0V)BOJD0>+JCb#eQQN^U=,hV<h:Q:S+uZ2k1;%$TCGaejYZe5iUHjA?1+X`>RTrhM-ZF#^10&M
Q"uAB&j)?b;1V1Ss.M2!`CVH_52C7MY11n\bdU;(c.sZsK+M*?Va_J8Gg"B$=MP&.MBPGmdfFH(-.%Zs`]Z\SUZGs-LsPi8DiAOD)h(iJ)m/7Di"K_3b
_P0&<Q%@%LY_-l8#Y'3r`@ahXWV-FJ6C/Thc7*Ud#D?cYL27K&9p:pCI9DS*g04B_?!uG)E?lHl&rY"K"jp11"GiR?7*E*46<$pXH%-D6!M^JjO77)P:
QcjBXgX4`r>/Vq(D?EUmkM<L/#gM.+rD?n$53$f!S0)ZqXX-lI#o\RRdpUaXGq*H*\KIXE[S6A7(XAi23O)&uBN8j6ET8:@ssDOB.bIXBEqA-"p][*kZ
7>?ce1'c$>":Q/^YfK9E*rjX[Tq\6MH8Ma=YWLC,t-0N0ejI!E-)2@$@fM;e[nL">k3p<XSY>bX\ffN(-/paq!!gZ^OB]B:u\J>MS7)P9/mQT_riONl?
r-M"LTQWmbGY!Rht:%T&fo/RLnp5i]Zei+?)_(mb,T^clq8qLq<pf4'kY8-!CpCcc,gX3-E"pmc_$TIWO)L[F6eAu3pY*-,&%tgeSd$490Uu%j!NR4tQ
\K=g^&iF!r[%K[@/8153V3&=!UD_<pRRHCnVKYM"=NC<mIf.>`h>Z85`%Jn<hq%45O7M/qDXeFnZNHf)><u`@X=NK>,._ZN%kjA`6h+CrE<)`-p9_kLG
N4QWnqNdPaWmFqfi\W=$ApW.I\U]X&ki7mVaf(WH%:sZ)aKgRf,-j+F3=4r]3MMV%q].V@gD,K'__2Al;j&sT[MN,*\J3VH+*?f21n5^4iAaY\)(]*lq
F2$V:=:h_O@PnDHfngjCq_enq%E<L.J?/_t,"XU_gdV[l(H!.PH6gB(&Z?[NU*C;#do&HWfmT_k(uh@buiCs,ReB[N]#W9"BJr[o'=(HFUP4RD6q^Z3N
,4>o&JHm"WOhiTtaHb$TsrlVur;Z.Ja,obpBY"Yd82q737kMUK%g3_0*ijABhX2V:qKo'[fTp"]tTPod;211s/,qct5KpMfj*<6_lm4D8soC;2M[Bh&j
Z%p)+_WXHFm?^0GMHqs0lb'9>VE0aI0R+G6c)9be'rFp8*./t[6b].^T6m2%@0RUD>d9951N3&c6odD?"@i(/?aq7kDPT\e,]5(H[B@M</$P-mnN_dX6
'",mpr@(U;9$#n):hWl-`qcc'8F24nOK,_!E>@SDScV\rbe`$>W/-%XJidWUK$L/_eJ?^uUFDdj\'Z>i8;drb->(Y826+9ngU1=&dmJ^E?i&q-3ZW;q-
a/@hpRP;"%g4"EE#P)jneq'\+1k6mG>QJXjh5Dl#$/d3R)pXt8%a\D8=4.n0=;:5Rt:#3b0.I7,%3/_H$1%YI%gj;Q#.S"Y2-^Y:[&MYq!C^mF>[;58$
M3#NUa3GN`s>a"B^]K#V9m?+KLGbFpptWFkds^ReacqkdfL6>bL==QBmmec92g@Q`*S%'Ye5pPKfm?FB9fhCdP?TAm=%=`L!fqAPb+hdubVH&fpKHUYU
c[F_alVD-!Jn8OTf;H7\FAF-*sK^]=n4NY8qKd1J$<EgjtILZ#>d%K2!5#+gIt/Vd*q\OA`AX3iC8B%(C@--OH;Z:Y%V*k?te#QjA"3MDnRkV@<rPHrn
8ANYcgS<9)loMEflaGoY5-K>6$%Fqc"NunZ"[^#lZ)Ruie.J;no+g]`X7Sg3jCYE=E]>N?1]j\OO,tc$91BBb/@*s8YDY\V12Cok=W8nV@@REIDltNo-
\Q^dTAIHq&Y?$a\%Y%H9'6KJG^#,%DeilG1ao:u`X<+@pO:-`p*\PJSP+f\Wi*O%aKm_f[W`d,M'c\"g#&apjq(,E`j!jCV]D4lM.dr1fe'9+r-f[pEe
t:]$ICkNlT^Vn2BRu?=iHWQUX37mC!lJs&ak\nY7O?qr/>fnr$n$"g4<V3K"-VS[ck[Fk1%+DZ#mCc'laUV>8mc0u.Q0N6+HBQpZE45qRgFKd\Ui9?/]
je/FR!%$N3au,Wt4HI`hjc?WpO"j%MF"8E>OiQ4"JSAB%b.g]CF#*AQrA-MrA5Z\W4B@()"_IdFMT#aV]mU*t8V0bai76Q;,H!HCHXsbJh+QD`/TCGsG
ZM!`5gY'OVR["&Y/,rVWS22i0a;Y5IL]UU/Hr&&g[)iQb=k76YSDZsmsE%rMX=$PR:*O1<kLq5`qMb0eReXQ%K,D\`aVK+;CaNVe\*WM>DZ;@9e='aKk
2=K:GDi]d(b7"5Df[#K:3AY9?=mDR.IT6mY'_K&.%?c=)WX1DI%%sfFTZ#B!U[kDsEeZLZ">3#hlqqUWK_T;;,`qaCEQo'm;EF<:G:3$a5[sh%k0OjG;
6B(Uhh\KDlW3>bo?c[K.<;+aPr'<LoNNk_Ql7Xf<*ftD$5Hs+F#f-UQELd84hTH\')[BsIPAR_[1>hM+Uq`R^^2:G@&?Fo9aT*Y;-'FQ7J&003SX!Gud
tPk4$+g\6THfG6O*t.D61aIVrkYYP#IR)2(8jA*Q^J>>BmfA=)kHH?)@\8u+jOT^$Oo"O;>Jh$WW`^JI$QmjT<^mgIQOWH<g^mNrY?FDWldY=CO`)ljd
Q*O!b_$UoSd$n.TrmDjQ*_@&)-+6^?Sa=B.Fu+FOK_c-1gP.7dX`iL/@MIFd97TUcCeYYaj/FO-KQ20A<`&lr@jhHDUM@`6pd4WN#h!OaUpTH4I*5bBK
cJS>_O#C:X&HK</Jc:bmaZg>sfWQ%7VC0H\EKG/&U9;_n/NX^A,omf$:nphOF:f"`OFNAXU6)8EW=i/oTg9I5dWr%i6aO_-8h5qZELY[_TR0j*qYhm/t
,fO6<@<m.Id!*o7*%Op'jnd](7>\:=iX`k-$!):M!!C-B\OoP!M<`__heff>X4@V01h*B;n&*:a^Whsqj4$kW[hPRHs^?O9tL^s@&DjABi<S-4Fr^&pt
?.W@+4[?3Q@!m)O:u$jUY$F1re*T\n)tD=s0k(dm!`d<4h=^e4kuQCC"REu/.X<7?pZ=>.,0H$irba,IcisFY>EPkZC[ClAD%8&^bPL'B70)L?hpRhce
9cU$Zc$SVh%83Y79XYbR^pS]YS3GWVcE(seG.4fGl'h".jP,6H0(`CpV2]8$#RW;gU(`l5KY0ffN=oZT#jUm]cu3<='4502l8<&'[%kZC4k_sZkWEVI@
D@OCh9uK>Amq&e3p>;<4-7Ok93U'TcLV95Q(h/(cK?6g4V+*.sN"3=K0m"TgS?7"h>eslRY[EIl)h(V+VjnU7_Tu.Yo:L`+5d'0Rh,S\h:,unM4IT^<^
8>d`e09K'lPt[R/ZegYN_--C:Tn*S=@MHLoc;d>=#=+l.j<ic;lWm9ZdcPu($86%'hh-54Lq@Y5eVHZnjH[?E@)<QGX:8Zp;]A^X6Q/g/h%O&MLLEBb7
oG'd56e83%9LN_YD#EfGfDZ_eRqNb]Mlpa@+aCYJcJr^PiiE!fGID3(#@t?II[3=u/6[QH\Vp82V'ON>![>&L,Q1=X&AmMBiUArAu*DBG'#:J7f'Y+\4
.5``B.Q/%]V5HX&3@;?NhVQAlUZHpclABqC;/fJ+gf8AGj`jCrb/GB6;p'g^##A6&mC;UL^;srJM_"<fVBYss*bq?[\/[H!N9o]*]n2]jF;(CP7hc@kD
A6I$$tne_C5l),8@ueJbWUgdU'HFFP[)6W#e/a$X6!jiZ=f_\P?4Zc%hDLjG!/=pCOga1@s`aj_=Q-noZ\J.8g3aYd*Js=I/ih9s8;fW2m#A*JogDVGn
GEG#N'$#d2PVSfFFD._f%_k5OCUY]Z>uh#_%/oU[?O7OWGO@Vf,pBWlM]c)!lsm3W/cg^O,AZ5)/7`GN\/`kND^C[)G$hE`r`/^JBI\DuP1SI2E"rQl_
lqa)>>`JFZFg$msg`?U<IPc1,ClI=77:rE/%7h#f0a!T1Q]oA9\%(P[%"Z^SddNUCi5@AS=_^Zk04c[NL`A,d_A/,Dt>?-:][Dl\]L7O]]pQFA=#4%Fi
LB>r7nf$c(e4[O,-6,1nFQU*G*,5aXg2d:q'nU9'dbOa;W+OuOWme0PYqTZeP<fjl(H_4M"WpJMu]!3Qr<NU.$T\*]B/MNX(,hV7XA-nU^J5M$+VnicU
%tGqTJABuZJD9Z[i&s,fCJX+P.#01ImlOt^Z*X-YXlK$)D?j[ujd3<l#7d)Y_ZiThaOTn+Dmic?a7!.XLT4ZC$:5d6!ILatZ:@KqUV/;(a=ZE@U7f#->
\f#'_Q]%I.6(ED"Vr9^(?N1!^gmVb/63,CK9"b9mnKDc`?.JrKI-43p<eU$4eaXC-QrQnT1'TR+*6J)3.FOE"fq/63;OHWl\'%Er#hZ;S&Nig4Aoab>S
o4Ka.D9),GHsdErb9mqhf@+%fs50>Z/TPCZ=R6`$_BT?bss\Im@_&FY,osR,k""??TQj4Rl))DIc@)k<+^*]'bBjo*MkQY.kqQkO`f_qtELu#V_D@RkA
^pGr+-_gHiN4`!fQa$;cjT$.d[(+^6'20U_+*l.53%kJ8dMB#3!Pljf]d/u>9G+d80TV)#Ih.80dI!Q'44_rHu;Z_A$"0<i.s2&JV5fM8b+"2nl%"#t0
89_)/4W'XZE]50fFJ^<sBcC=]`.YK]T"jfUo(YQ*^f_pU-"@2#M[2%2'*aKC!<5<7IeL0HZWM"=iUpcaB8olYmAu+Yua8POJC[q)nNFu0Y@[)%J'Y$<C
:8/0(g,`7[2;*%d!sR:o/os9Fk&0F6BNFFQlf]aMT*\^'Kfm!B79r=!02a[KoG`;70O6A:;_P(_\"kL%KU(hLh$CT&GE4F)1f15>"LA0fE5hX)GaMGK.
=JGiZLQ:C$U$0S@7SrE;IlpKmmZk?J]J-2<2S4_CV5&R5h4S\#P!m"2cF]a..fFFG3*5epg1Ci$F[-L="*gbiCd.6!()Y(Xa?^5\XA]7gB8hu7g1$_%>
u@SN`aup6X)H4cu*#TGM."NUOB8/1TM0tR`a<e`%jh&:,/H!&?+&b/%DG_/1I$KQGP$+l&tYuMJqRIR4UM88q^+-dC1u%\ZDCVNCms2eAMJPNaX0"&D"
W+^Ge)2"Y/[VYZLltS`,]-Hcgi2<)<G7,`Y%Ijs)!<]$hbKqk#kgEpPkNgFBcka%eRkB_\c45"Y(<SpRfCp"4SNo;Y3-HZmcLKRXoK0NFFEo%+FTp.o8
W-4Qfe-,)YHs7&'qs*1r_ohk\c,^o:DpMW7De+(Prg"@IJ*\cu=N,gtiV-$tT(T;VC@.if5;[m:We/FNL)f[csWNTD&!4fiQ_mC7_&>PbTdsRHP<?r/&
-!Q>398uas*>I&RLYOY6Eeq9/OP"-.)pYfH?T_39<U]]@e^Y9HC:q*PXK5A[r-8fhZ.pU)S^rS)p]js\SPQ1"C93Z#e(6(+GDN9A-rCI+,#4FYoW!X/%
hLeY;XEf4=%*_XiXi_1"lD2_mHUD_X("ib?4sU`QX!"#6%W)&[gn4",?!4!0+<eMA:o\OF$[juPNoHWN#Yr(ZP^u<gAM2:<CpkGE8sN]:$jFj8m]J>fT
mma.P.Q*@[aE1m$P'IM%[D@74fh/nl5634W#TWRkH6RZ5HKp%!%]Yr&Fk^2UaI1Yhb/%JR93)H"4n3Ii)qaUkU,]YH4\>i'F<-(&pD;5gU-4Z\[OS?EE
etIF=s:N+*ZjW;BV9`UM5s/,,4DSttu2o[Z`KF]_W\D,t(!.=^FT-0#?(@87sbZQS?*Pp9%_C7NNMOmM$9b;;k3,`-O3AK`Ucd2$!(`(tQur8`lQ^\>=
r*G)k?*B4d;@I>0dHbYJ;Mbc=9<80YP$;*[D/&:.VQ<CJaY):/\7McfSc-"(_1KE#49U[32<]d!2Dq8uPp<!]<M0.T('3]\m2aCe2.rImnaXC`Ypg'^)
f!qDq<^G^r1O1GS4mdZRC1FfA22,:pHkeDOI9+NaWe9=!ZBKB'4d+,doTpkiCpOrYHaOirk"F4J,Xm#Q`+V=HkD]m5=_<S.#fea,;6BZ0;,+oe*2h18d
oRn)FEpG\pj/[=FXKfU(H/^$Zm(`70=@[%5MR+&V$^AOd>1ZZ@Q+PJm8;NgMPh2p@=o6W44:%0`WdeJ$nQ-5QWgZQaj5Srms$QU7?o)S`NXr-kkj$<ms
L@'k'!;ZcaieT1be;LnB%5)@2K\E58=Vj:'aKF@`7;oSfsp[KchEj/iefs=ET`,Bn(+$/`-YT`^us4jP3[3A]#(P)pUaNlc'ECRB=9Eo`_Pm_slne[FK
@W_R*'2d(0h<9M6_hcE,<I=O9?3>A$Ps3Ci;>l5",jXt2"d.id]X\28W"OsQiVh'gJY/*e#o$qsB#5`&]k)M24;nI*be4fbSOq/tiV]h;nLL(sG-'ec@
\@Y;g7Q)Ii#F/kh8*EU%Kckpk#Y(Gb%S'MJ<`eoq-OrUG'TjsEA[4,&f'K$f+15PS\q=4!3Gis5I4Xbd_Umn@^2"7?O*Ec0aU]'3?fNhHo-"QF7nPBOH
WW',7B/b2Cm8mOXH!,.oGZiif?f\MZU7hXB3$ZRIGfCrVQX*fA_=kX(k8ZOmeS0fi?Ig&[QD,D^h3"QbG<EN.gGVZdfmjdu00o7Y'N[7+d?:M:Y0SFIA
PB>D."V+BSgN)Efa(DsX5b(69Y7SI"*E8X`.n1DZ8XP*!hdE3m1uDO<@6;.-.EL"C<`&9Ud>i-Qg`FhNZ"f`f@fVeNXZ?=OgfNe&Z5A?rP<`([+l0QOf
$MPKCu@d4f.F)C4T4UQ$6j!?o7m-:.&S1=.'e'Y`<.#mNJsEl5W=@<[;4&@o0(*`S#DST!nN!lCNLoq#g=<(2#`"D^$9t:a<f0.FaHl:n/ShJh%o-F(O
K[MJKbO,C0%pbl?GL#7m=.#gUL!BJ?Il#M.J4K")g4.cI<u#]ode3UVbU2QDnVf#35Ag[4\JfDeWk\IFMtUN$u.7K\7,4Nc;]._>aL?qmM>+:-+C%Zn4
2/"8i(/U(!<nPM`4?Tkf.e.4,dXa;)CK/.g4arFC!/M$X"QSqjEbbLt,QUVDDLE_6@-u'W"W1lj5^:qYcC!tlU$&u,'F_-\Q2QR59hR*h&c#,N).F,Na
5$^MZp#$FsbRT&i_6.`7?Y7SG2bIiE<<fA&[p=m@_-ApkomVlu\a'oL?>*>EY#o[XU8.Rh^+K]pPdb%9acS.fe@8&3@0faOZG9k\+HAY33QI_)_n!h?/
^!K0#9iCmU^q4AL&MDARXo$-;"*O<R%N[.R+.kRK2]dnBM7)L%Dm>BD5"U>Z"&mlB$:k$bdTgT\_FcD.U4F.HK=#"nF:Xl-!bEK^^>K[)BRXl]?G#bNB
;XPCQ'[J%W*/ddrqb3V$DP0H:b/tlk>+`cQ-N$P>G:Fhl6G_e)rZ,HX-"m;(X=5a(UNeg4n.8B1e'>[O6kl'87G:G`?f>q61)b^VX1_g(.,S#=rl6cAL
O)AsD\=d2)i("&jkI4rg19r=n81"L>B_e./8UWbauM4&]jUC0eOMPP&`;NCTdlX\-'$As-(r;WRghR:4=siG:r"q.pfaA>m_HUuREj84ZR0aUS>HU0rN
RKit+1m#BgLK\m39n']`TOHh];2;YCQ9bIb,NLt@R:DWpaIAmhW=iM/J01m_I=,:[hd$A>K"n*$q(N2?fBV4N)rUlE=W*J"&Z&R0Mra@g:Qd&k"b&`?J
HR.?U+)R[hN-.<]DCr**fZ[RD'^]dSA4%O]YHl](29'pClkjg]\H\'W#kq,Z'MQIB$r0(ZeSo9.)NMmDo8[!qZIEK_A*UYPiA+n5K0W[Z=):\/Rr"AT)
_&(]EclYib9jM?fV_7RZ*7dmR!L,V/i$6T8FpP+;5lH^d7b.X)AkBOQB#t&*/%/;6tpb$.C.E^8f+L\S)$&WUo8u8:NhEFc,"JiW.a"8-P786Q$,02ae
39b6%(h]gCX'e?jlQ[Td7b7$CLBPHk$9C_:PK6s&M&$6ub;8H^aq]q!rReP<(`#RopQtq98Fk*rWtVa1'%s?p,E>fbht<TeiedYa-l>*:k7nI[%``6P\
_QL?bXI'hC#1n)@@LVL,5GfA6J0H0U)a2$LDr+1:g/G;[-D\)aj-@HX;Fikq&5m<#Vs4r7KLf?;#m9^P$;OcY^fEkTg`Ls]P<FT<HA`]4=&$DdD5T727
dRNMOXgS6Rm?2(BPoo>@aZcZ+`^S>Fa&*D=;kZn4BruK?*[**PZXTeDX_olm:3Rin]',sHZMr2EL@t%@$Ts*6t!7g520R%!cTUOcW3OP](U1q/T_IX"E
D<.e.AL@ADX\RA'2s(++Q<i(El)A@,gML'pZsnG(FFOa6&#4#4ajt,CUJmCk0#9,<[HRq_[<84R!9.hGf+INR-Djp_^qlT_V@a/P'!JRG*cbocMF\opB
I\-%)!7VJG3cuj044K_/Bj?8J#ktK_Iq&W9D[YgQa3L13?\C=([Uam3l!q.5jT.a'^@rX@i'.>jH.f1kJ4VXEpGLTVoJ`bYr[%"drEV4!47WMiuY6J?l
M'eqdTsZO.X0LXY8qi/sEo7A#Sl?]%MNs>N97UQNKmo90R#048>'df!5,NS!2m!J$aT7NRs*e5\2Buh6C*4XWf-<9iS;7^MB/2-*gYi[jeM+#o??m\0:
ES_e/AbJ5NZI)aZ@^TJ1%JH$Xl^(;?5ISmopD't@XFga]m>W6><T/Rr*_,%_(SA=/E43"b>MO/\-4PhJ[c*1jilF*qrti\5fVr.i1VVo`4gs/T6`F[0H
sfU)3&=;YQ-\$9j&SF:T&6<(TPUd-L!)eGbp0%m&O3,K44D7M"Q@.fi=VBToAh)ig)]I1^m];8[kL^_QLGp?7,URra787G-Xb%a:';9?q_CiFSMgUk.m
YiYkgj31,NBUMjc^M-MgeZ=1_@6iB/J6L.3)NN5^KjAJ>.qb+KG$QAZ<r?gnhH;ltd;h+54id4'f?asKB'=RU0!/0u7bV5)#MsL2rS@n-Vhr`@NQ$`dT
R5^JhuCRF-L^Hr`WR7Mfb90+:`=^N`eRQ-WE@!SCNTlqnX?j/(`1_,&"?I+Ys&5P$A?f-<sb@X54VpVLSZJEQ$$JdeVCZJ5IiFj#OLm^!J"K(<k#)88d
iSBZ8j,f2L5bpG\8.GD_Y9nEXNu"'P+J9]fYBZ5O::ml]SC#j36bVFtK8#k\HC)WZ[Nne-B<]dIHGc8im\0lJM-QMqdMH8UNG<UUOp&h2lcSn+/\[Onc
m6*\dFX<WIm\;be$RJp%-pX%-83]kL5NZH5TQ1!-692l=uVJ,UU\S:A&YJH$sF>:FBsa`/oOq^g>?.eE>0Z!:XbIm3JOa7%5"'>4pX0*NHq#iGJWnd`)
2C,[8^V[k<TRZbChgC!_Momj"Zp.c,/BM_'Apaq5%TrY_83*9jpV1S%h$i?)R3A;S>h,!R3g);a0ghLhsOpb8`o0Y%0]N4Kf51g'tZsFPo2M+,tC#VUO
8)6ZTDkLT(L-8K:e[B*;9A*3J=!VRQIIIV0Q%Xik9M+Bb[\kO*hI'6>Q/J-F<j8/Ee\[lFM:$+4eJgBB.+rJWj5;8Q%'luI6Nr8IKkk/]oVKPcOdUaAA
rYX65bu9*DWRb8ICm1if]c;`@SDS;5tT(-Wh^TY^@)S!h*l.+?qejB?ADh/a\JAO!VjjAn&&n\+Lu)8V/cY_;_(q"T::8ZMmC?@qSV9Q-Z9LDK9KB?%Z
er9#3><bhuC0,J$=.bJ)&"Ept,Mts0l9](kd7J+"?<0]oSP?;SO&r,f=]lr-U@-^BjR]V9Aq;'n,<QrM$'VX'^q`=Jser$S[.a5=(JS5n#W[fh2A!:H2
)LkTg!k>!PDaVGLH5SQsGo<3:P4anE%!fo)[nSqR_)='2gUWO8:1463[r&iHX!`b".+Jr6C'rX`5-H>*hD(!U3a<W6rEFO$>h1od39YeaJR5DVssV/@s
HYW3K;'ZHoUBq7c!0Ds2-mP'9PdIOT#f4(^OX%07][I&Gcb7%&dlt4>;;su%GpWte''6#A[r_5:s'q`p_q1oroZAjr#fBb=6RRH_''\OD<RG0c4JB]+-
+`8usZYTig"9]Mll6->#?2g4eUjQA=De&j.1CuT9difGD@<2_hR@;>?&]SS2<p9co*he-N3N0$nQe`RO\pCO8Ylb#!Ch?2Lb/C4=e#o3T8MZS#`U#Dl9
#9[i%H]^Pk'D<jEOqB[MTY!;_?(0!dOM#H;?g<4a`DDtljKsQ._aB\V]Zt=0MbG<nO#hA>)C)8mZO>3M=C'S8N5AY?P3rh58Sf!S?Be7XBA)V=l_>&FH
m=b>_t07,k_Y`-8=GD]Dt.g53=nVad3@]YY5G4p+:,oRRh+YqQijp&![fJ49;-k301Ed(XpTa2du5A+di7F$BtZOebNcSOY95[9=1`D&0uScDh^2(9Hu
c7e&@@t.iQT?0@1S^Wa*gP^1u=+W2t`X0.&0jVi/Ruc)>5F0+rc\O+9PJFH/]PJ-Nm6%V*D?7c].)S_"E+6DE1MLe<Cmb*fntre=ae(<BRbkaNY'7gu\
42.'s+TV4D5J7Y:7YuJrm\JKWZ61G/PP8-?$Cj8AXCE\W@b3@m$amk9f!=J'&7H3/bkt#_h#%Y:?&Lf[UA-cTp!HO<\P'/t3To]'RR/cpE[Kc4"Us:Qb
\Y^EOpS:hCSQ+l'$t&b8/,b-+q=XSf]9AY-jU%41U=)3g./DA\%*A.i`$:gbUnIcbhV?p&W_%&s6Y5_(D^#@l9PLX'*_Esm$>'h']&aD;npQ6Js.Q@7C
[!=&9j(JA5%&<niL^FLFD\[mT<*m"rgdNe$69MRH'T<WB`:E\"-a@Z!Q?Y0QDVcW<aGW>CRi$XnbQ+P0RIqm?eh7;_KhlhS)JM[`qc:6jd*=d^33.o4#
UGQ??pSPnQI.S/-QB@]O'Y^UG[fC"U-?qD]*I_j!@oYNO-[O?QCK.HiEU'U$38`79#%M^\0>t@OGaJ.m&]@6U%]pGnu@q]j;(/f);FA-t/0P(f'U#\]h
5>mnj(h),(_/.<5Sm="tiXVG>Q>U>^XMW>T</kRqfr#t#YV/W\SMEB`]6(Xq@0SOb!0cX0KX(j6s&ZqS#Vg]GhGFV>BOX/hKl<p'ZjoX_@/;B>ne/g0=
8/P#S;LI>F523:pG^0\"oaOHkY6.kr'pDH&H%Wq+W\j>REOKW,IU*t;0&U-&:lpng&1X(OK0/?(=VWM?@`gUm_5/@u3=)4JmDX=&<K;'6)S/5s/Ps3LU
^T*de_*[fnI"CbgYOC?1[1)H/p>raUXBQf)9qbUHF#:0#0*Xs&%?k[J!F+;*rQ\2PRe"!@,Eh:I8InQEkqtKArZm_*fdhJSXRnp-j5uq=6@EI]6Z5h4Y
[=ce52m;uhJ@FCd$hip#t%ARXXS.I/f+:fHAAi7[=`"5>2M\LGfUgJd5=jS#8uc)&ZA^m1\1C<:!LPgqAK2Od108%kQ'4V746/D1>2U=rL%#IKm+nYpY
NZ2GBd-m`q77AZbq-c#f(N[lX/e4gLY_;m#jcA;"I7CfQL[,Ap7ejl9MDH!O7m6Pc&0s$j=i!50>@kMd)*'8\6jfL5uec<.\2=j,E!e)O1\)(:ba(=-s
/oYQBmE<k@]'I4I6<!CDXn[YF:E]Ecb3K(Es*jHEiKCNW4**!jau?@L9SVo0l$\;d=2FD%0C)&>l]EIAHu!$T,"abQphpm/5g/ECtnZJ3MCe)kIUr`Li
1R:d9/:\V5W[7T!kPTOsZX>k5^LoKH\KI%/u"D>o[=pb&rg;pCrnj"uP4kHj?-'YCKSrGhUiVNC#?m"Z1g?1!n>hs^0.YuF%h*6h9[>@*QeKm8<k,?1:
CID$!hUPr/,Z,[#PCr7G*E8]WS;'4,D/(,*;k"adM7-!3mHHl05:B)32KXYZH0Ud/OCUUD%DFU:2\*t]X4]Q*#SlTDX#*)@mFFfnPSS#eMNDH-nGooQY
i>"Ub_OC3O]#d@U!EK#aJ_*:I-EiZ(qQL/%-1WjUferI)1qHJSfc)B?fS>=_elYa3aidO1m7YQr?d[pcs\o1\J55kHW]hE0qMlG*'l*Jm+2WtNa<t/6g
b$eXgdop&qebUn5L$kQ:4ZaZ57;ZkhbX_>n:"<m890F<?pIN0o3MKp2T9=da#$4o-GBTMYEn-9$bWlV=MkqIhE&$+;L#0jn1^-fd^*-cU3,>Hq"R;onp
ZD7%(W]L,)b6$&GFH5^-2=+tKT7XR?;Up3^J?dn[pE+>26tLb4u14YChB9$j*Hm]!/.PB#6)1AJ!JE-1UIpuFF$X]Dof)`td8j.\nXDi2![6OCOfd6T[
Qf`nOH#p<J3#B2$Lpa+&%pt<>)!sY'nq#W@o\muY#PhHgaA6gX5I[![`1&!pGb=H`h[*VA7P];I'g?V44J`LUOJqLF(Uo2Zd/]!)f8ZWG=9m)F#:)"b_
7g_Ga<>FV4^Uq"]9^m=qd8^:*ht=D5U`'PpQW'B'K)T;>mUPee3$'pKF3QF?[p.Qom>Q>,QgKuVoMt']d!r5hR&6UsnGG3k8@8TIJ7n/m"^\0dk?CV:2
D,oT:D43o:BV--$D1`gQ7iX$SW2f.;AI&rFT4dS=%GWfc_j7-/rnMsMH@q$260hn$])e<*&lHL8aAH&Wln%=$RR5&C]m7U#BGb8m`N]8mC0E2]i\*!`f
l+"g*,4.lq)s[5<>,2@I-ro!hJAJJMP6PTSdHL/]]PJ0/O&j.uOngPRa<K>c)%P(Q>NXqIF^@eGk$u(Z2[dB%"$J(rJK/kQ9/E,@>ga]u55IGWO`4hn>
Pt/d.eCNUdgAW*Z1Qk$Wet<W2ss?iP'EB`dZKrdXrds,V)8I;4Q19$JMdSIUR*3&A7gWdbPErhqqMZcAsQ)E;\F,+54sXF*G@')[^f[^F@0MKRR^,]Y$
nlWIYqB/!_Z=\g&S]']H602:M-T1`iT.$pcA?VT#jEn-uG^FN+<)"k\$\A0RnHq-`LH5N?(_hm'25t&70Zu6>Q2hC%3L4%fR#<3]K&;Hl-TLQi'M?RO=
s'9g6&"9:8^Tj(_=jsVnS`kW5>YQh>fhCO#6rBsWJr+5tC%\kr=BO<AQJmF<a:qHn7Sg(L'.AhB`%"<"H.:b1"':[f&;[K[!UE:r>G_lL2L*YWc>RH[!
7J!,"AFN&3d05/S:bR5Os_t&'"9C/]93GEV7%<q0Q\#ufr\5J/!.U>1qoaVl3;"si#6+3A1>qGcALCW#WY-Ld(MD'n+SoGmg"2fYOrb3rbLi7$rBi2-s
C(W2nlJB&&X"lT9;(;basl\Ob$^FB-:jqpu2[?Y$mq*$QKP;f-5<M,?JFQTY(b>P"HN%UlnQ1=/Z;hXp(:TlRfkbqOYG<:h%W8V3Dn7G-+F-nWFm0-_3
fmN<FMp>!T6V-P)&GWX/8IcG//Dh556Ra5sbo3.9kir$HDRVflb?:%RKbV8j#B<k"utbd]j,alb@^&2tMF[MNT+:RcA4705HSViZMl()Edi2170iaWnZ
=BAATR+02[L*r,VH@KVr(WSkVAB;XKK<&ob-n&bGUorUbdo9?]f;VC"\]!=ok'*)nsEOf?"R^nPu_sP*NR`mqF>EZdj;,in50\92C]dt4pBi4$cgb,8f
NWJa2<-5IK)]NRm>IKM3IaCgAJELK0aMk^FhV^`4M6:`PPgb75\X?-R;gW2NJuaeLd2C$Rd+fnG:Ips49Ge0n$5ELfKt>Xa,nnWk/cP;,=O;jI_ZOr^3
OXLf:`UgOR$m9Y:i3eAEj;V#\/#s8hB8d7!X.+ANk.Y!0EUS$W#=15+TlWl`hS-S=5%]\iM'@1<[h6IIE!<]MmUQ%(L]1.-GK6%o6XR1Ac<Jg42\&rWR
Yh\4XC(Egddu/3iRZ+"7fthe</BE7@"@F5`LS<L<Lie2Nus]msF,]_YVXE$IrE+O1eM;Ji`+XN'gbsO"..KO)!PTJa/TFEO)[:g.F=0,(W#[Hh'n/_It
U$Y9.E!6=Lp13!^rm'al(5<3bsr/N<o+:;pZ:1iXnc30CRV7i[gpf;AY0#]9rc5&N]UVD9^u&(>gHSrWEaKSc/#U1KNA3/pYbFc*id+$Y>KOWAQOUglD
N=8':14pq]L(C1K/-EuME&XeZ`JY?I`>[[cjD)*,<?]9csLUd#Nh]6BcK/NVE1TY$n.$W%gJk6a<Z-:5R;3kPD->9B7)5=^"_Oa-+>)=k5$P2R8:lOL^
L?DG[]F6*CTOh6,]YlMPGJG%#;)f;-s7!gYU+oD?!LUb#MD/\R.UihJRrh"$916kg.k9!@qoiPQmZXn,Z&$sR>5PP2gML<L,q"9/cp)fn"H)1)QK>H*h
M2&j2X33^J)mV?*dh+$B1<Ye(bQ'mCCEP:(lkn4?fWBFm\I!'+Hfs."4)Skk%4o@@SVRE@g[@%)Ld`5aj/4j4.ft[krulc7e\"`_qo;u^IR"qRFn3C=K
m02VPCTL)HeYH/1O1F0?j6"cr7dhiFH>E;gg9:,#*`<8N';b:lZ02J1"8K*c;]o06o:$r=EAY7>rH2"J^WAdS6D,<F.'tP3q]NfbaQ=nl=qd%X"P8Ml6
p%]P6_s"X&&g[#X@YEjnDUOA/VcW1'1Jri1rT0NO8ei8knUdc.-5Urr)IDi:&h:)5t9bOAVS+n>\d[**'T8/`$t2A6)n9nZ,#M(WrM!#&s^H#uMZ&]Jj
?R87_2D$c(D!k4&sb7_bdGYj4'Wn2KVAJ^\QgX81.+pS&:O1u\0OXb._Blj7i.R0DN6/o*cjgcK/'\k$fFXXP&q%09S#M+_i@!K3Ms4dAF%BQS\J:_I?
oLVBuKne5Njqd"t1f:MD2_8aYQ&8^9%;uU3@fP1dR#@:6Jk3gP9)Ock_&E2\pBG:dR]XY_H9GG#l8iTEmOT"If$<HReMQKgO6s9KPCoKVIrp)7-RmWdm
",0mr:?ZnrsqV;(u-<tSElT6Q^\<Ync#3L&kS@biH9Gb!-5Q&TL(6=e5ER[BXLP7A^LI<p86%IL4T.mE@<9J:Y1jNA+Y&H3jV+e4T]qSeksGe.N]bnYk
-)"n2Mngoaaf(^3t-Ol:9`oaeKat=1A30-e&@(,d'Ws<%E6>FF4?om!i$;ip2V-Tm3Esi'q+L%mV99iVAu8LR0@n^RQYMhu<Jerp?ohgY`#,^]3])s2X
$rqHs9rfDkG\J,O;8qs4:D2q$le#=h:O)(2h?4a`TiDl4e`b"$nBDC*Q@0>Gl";V?.q:h4+k6TQ,YMCa]M<Q&=1g9:`ikh=/l`K?"R^407gMKC6IQud[
P,:gtX_jl"daAIPZSKlOK<Ykj;;TQj#,U4U,KbCYo.\Gd"0t0gI^tY(JRmcj66etQgKn3Z)VdMZd<]?cQj5JhD-&sn=XBJ$D["XUiq13@<pg$:"b!WM<
eHJ@)Un^"5UtV6tj?T:h=t/E5a&n*Xn>*6r9Kt+fR:`2BA$u48`<*%X((*mr*XmIsD-ZsXDTluPTom&OI"$B2.+R]AdY!bDZSs6b:D;?(*]#8KRO@u@f
X0Ki`d7BK%b`=[mi,dK'p([;5r:BhCP:b%(#G?V)a!M=*[ET4Fq(R%R;4RrdBQQ^O%'9T$T9^C>/Fp'KgI%5P#?66eUCc>'/kf9ccrW,@7_(^?/jA_*(
^Z^Q;(9'3=3OhFAgHfZc(u)RRh[H?Vs8X'>(8*.W&Cj:8RHkqWRrHqPg>acZl^di/I8'h2Lrlb/'!6)`t^*l!24'a@;at^oe;H^fpaXCSCkHP42rc=Qc
5/Z78j>dZZ&$bN,?+E5G2Z>*ZoH5Z43]4Lq:(-rGZO\4"D;,/IL?d8Ee7!J.\u1]b"$IIo?[j)^FR\:i0SCq7c%aS2U2Mn.&h,/"iA\Vr2Bq;eY7[I?q
ERS?n'838)7H"`J]\1HP5X\G8nfnsPH&PAACDrN9JWc#('EV:#8=5Rt[RI#72GO_5Q]_Cj(hYUTeW206mdK.04X=C=06PGXe!GtO4qeekQ:hH#OCcOh3
\Wbj1GQ(kqDKdK&^)25$h+hV/_"+c*#fbhV@<hgK[gW,br)sVT^L`49O*f-R$-;lfEQMVLXqBl@OY,I'UeO3lS3+g%m!j[@[6%`A^A-Eg>A;fn1o6dVf
L%\-Y#c34QDB7-A#>Pt]HtPEUIKqWak2d(RZLGP!,pgPH)<?ELJNtGl.H0rhH`9!^+ZO(95.<sd.igE8>Nn1A'k4$SHcV6]oXY+/=%1u8<(.pTHB).G%
iN=pNt(PKU+dsXX?_rn<,):7M0&qcJDHu)VJtVgbX3PQr1;i8H^e*J;8l'lqNeIkRDp>b*>rkTk[b+K7$fp/eb2NRX/'on$\5Hq61*gMI$tjA)GeXQZG
o[c_Oq<7C=6A\`V5_Xu_MZaQHOV<*a57WNW=@7k/ff$5eVk"Bg@OfH(NWe'T(),"`C#D9pg4f'GRn]&,1FpO'$&$BIi,/,#kiPHT"G#l8,X$8BC>)OFc
&+j.='U/)Lu.=DV$kr,$R#@);8,3O"6Q).CG#,S>k;k9HHhQe9^OQtn**pY;upQtLI]Cj$$rgE1V=Bb,m\?,q9+ec/C)jNTVKaonD)6PVN9h#\&g;FGd
]KU?=Y^u!dTgeP8m_NMmD'm-1)Oh_)BgBt&GQ48!L$d$!QqG>KpLW+L!:gdCg/,"ICX;T$1p+BRlaa*I_)[cuCr7Lh;$`fedFa,Y5%e7YP>:<(YV+?A`
O(<m]66hUO62'%aB;,:o8Jmp[R/Ir")Aq+BCa6H-5JSR8":R=jY;R%GfS)\<N,aG",AotOA/0Xr#4h@AiT_r&;<#MRbV23g9CDnX'ajSP;D9;BE'JWA%
fG'*!i`/?*@)R<CLPN-W.]Qr:^-.=+42LJ4EIa[#giY\&+Q!5=#TsUC.AXK(u2mG"B]5_EY]jA/?46IigW.:E+cW_XBjVYm8,>EW=kfj_BqVjn>$B5Fo
JOr6l_mrVU?uIJA6jiWo70jTee$V^fCQ/757&i<@G/Ep*=>-h?0jEB!HlrHLQt0E(Z;jKJLVX2nZCn^g&&r:lc&s,.tK)u6slr8#&0E"1X/r>S1>KU(<
/pEJN";)Z!`nk+<1]C:e@%Xp>>+9ukPVTX,?m=*P[1J24HL^3rR-WK-:55]E-#sB,sAB7c>Z&2i+OdHC4G<r\rT`-,SXk5K>,fH9-p>p^=IGdV%f"Prj
T&4C7mJW:Li$0`1$U13/I[Xah.BLq&f'"rtcB:&rG_+dHp@n9l*A+PZZu0Mpmg70Bk0jb$7Bn9JGK.(H_MIL0*h]o+%J^nlfMoi,4fW^EcU&Zocf<'u(
:eHaGoLl[XK9F[BsYH1h,h!<3P()NQf^$0,XkJIl=NN]4jhF5/*]R*B7*@?QZ.pgY?US-Y%s3bgpDnRkVZ+q5SPJ#>5mGAl[u'(K!eE=[>$4[8K.mWLg
+.;W9mj)JES7fn>\E?3^%f@,bl$jNo#co?ZJBbO8W/Lo-F$ZJtK5UrsX@jNr@T!o1eQn_U#]rs!RU;0)#=4qtEPiLjaW9:t7*)Umj9S.H$U#5*%^*Dq9
"5K'8F%^;b@$$gutM%IE6USR"s>2RqX%^;)kWO&3c',DNU>[LJVEbJWGhnmHaE4B*BdJ#n4$EE`/+/4Y=u@;-a:S'>hooHM,8,@*R3Bp/7*8g34m5Lr#
,f[3RkrrIh<hVe'''
	exec(zlib.decompress(base64.a85decode(_SRC_B85)).decode("utf-8"), multiCMD.__dict__)

version = '1.73'
VERSION = version
__version__ = version
COMMIT_DATE = '2026-12-25'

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
SYS_DEV_BLOCK = '/sys/dev/block'  # a link to its device for each block device, named by its number (major:minor)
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

def compile_filter_pattern(filter_patterns, status=2):
	"""Compile CLI filter patterns into one regex. One that is not valid ends the program with status, and says why on stderr.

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
		sys.exit(status)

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
		# (total, free) bytes of the volume (of its container on APFS, as statvfs counts), None where diskutil gives none
		space = tuple(parse_bytes_from_diskutil_size(current.get(f"Container {part} Space") or current.get(f"Volume {part} Space"))
			for part in ("Total", "Free"))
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
			"SPACE": None if None in space else space,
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

class CoveredMount(OSError):
	"""The mount's path does not lead to it: another filesystem is mounted over it or over a folder above it, or it was
	unmounted since the mounts were read."""

def _statvfs(mountpoint, dev):
	"""os.statvfs of the filesystem of device number dev (None: whichever is there). It goes by the path, where another
	filesystem can answer instead, or nothing be (one mounted over /srv has no /srv/data): CoveredMount then."""
	try:
		st = os.statvfs(mountpoint)
		if dev is None or os.stat(mountpoint).st_dev == dev:
			return st
	except FileNotFoundError:
		if dev is None:
			raise
	raise CoveredMount(f"another filesystem, or nothing, is at {mountpoint}")

def _statvfs_with_timeout(mountpoint, timeout, dev=None):
	"""_statvfs that gives up after `timeout` seconds (dead NFS/CIFS server).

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
			result['st'] = _statvfs(mountpoint, dev)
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

def get_statvfs_use_size(mountpoint, timeout=None, dev=None):
	"""Return (total_bytes, used_bytes, avail_bytes) like GNU df, or None if
	statvfs did not answer within `timeout` seconds (None = wait forever).
	An error statvfs answers with (EIO, a dead FUSE mount, a directory this user cannot search) is raised: it is
	no size of 0. So is one where the filesystem at mountpoint is not dev's (_statvfs).

	used = (f_blocks - f_bfree) * frsize  — actual allocated blocks, not counting
	root-reserved space as used. avail = f_bavail * frsize (space non-root can use).
	FSUSE% should be used / (used + avail), matching df Use%.
	"""
	if timeout is None:
		st = _statvfs(mountpoint, dev)
	else:
		st = _statvfs_with_timeout(mountpoint, timeout, dev)
		if st is None:
			return None
	block_size = st.f_frsize if st.f_frsize > 0 else st.f_bsize
	total = st.f_blocks * block_size
	avail = st.f_bavail * block_size
	used = (st.f_blocks - st.f_bfree) * block_size
	return total, used, avail

def macos_use_size(usage, space):
	"""usage (get_statvfs_use_size's), or the same from space, diskutil's (total, free) bytes of the volume, where statvfs's
	total is short of it by 2^32 blocks, or a multiple of that: macOS's statvfs counts blocks in 32 bits, so a volume over
	16 TiB at 4 KiB a block reads 16 TiB less (measured on macOS 26 with its Python 3.9.6: an empty one of 20 TiB read 4 TiB,
	94% used). Short by any other figure is no such count: diskutil's is the whole container's, and a volume can have a quota.

	>>> macos_use_size((1000, 350, 650), (1000, 650)), macos_use_size((1000, 350, 650), None)
	((1000, 350, 650), (1000, 350, 650))
	>>> macos_use_size((1000, 350, 600), (1000, 650))  # the same total: statvfs's, which leaves out what only root may write
	(1000, 350, 600)
	>>> macos_use_size((4397836754944, 4098847424512, 298989330432), (21990022799360, 21987870756864))
	(21990022799360, 2152042496, 21987870756864)
	>>> macos_use_size((10 ** 12, 10 ** 12, 0), (4 * 10 ** 12, 3 * 10 ** 12))  # a quota of 1 TB in a container of 4, used up
	(1000000000000, 1000000000000, 0)
	"""
	if space and space[0] > usage[0] and (space[0] - usage[0]) % (2 ** 32 * 512) == 0:  # (512 bytes: the smallest block)
		total, free = space
		return total, total - free, free
	return usage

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

# DEV: the device number (st_dev) of a filesystem that the kernel says a disk holds, else None: a network or memory
# filesystem, btrfs (its numbers are its own), and any on macOS, whose mount does not say. READ_ONLY: the filesystem itself is
# (not only this mount of it), as an image always is.
MountEntry = namedtuple("MountEntry", ["MOUNTPOINT", "FSTYPE", "DEV", "READ_ONLY"])
MountEntry.__new__.__defaults__ = (False,)

def parse_mountinfo_line(line):
	"""Parse one /proc/self/mountinfo line into (device, MountEntry). The device is the one the kernel has under the line's
	device number, and the source's name only where the number is no disk's: major 0 (btrfs has numbers of its own, as NFS
	and tmpfs do), or a disk that has left the system (lost_disks). The name alone can be one no device has: a kernel that
	mounts its root itself writes /dev/root.

	>>> dev, ent = parse_mountinfo_line('998 997 0:34 /root / rw,relatime - btrfs /dev/sda3 rw')
	>>> dev, ent.MOUNTPOINT, ent.FSTYPE, ent.DEV
	('/dev/sda3', '/', 'btrfs', None)
	>>> parse_mountinfo_line('85 40 8:17 / /data rw - xfs /dev/sdb1 rw')[1].DEV == os.makedev(8, 17)
	True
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
	number, mount_point, fstype = parts[2], _decode_proc_path(parts[4]), parts[dash_idx + 1]
	major, minor = (int(part) for part in number.split(':'))
	by_number = os.path.join(SYS_DEV_BLOCK, number)
	if major and os.path.exists(by_number):
		device_name = '/dev/' + os.path.basename(os.path.realpath(by_number))
	else:
		device_name = _real_device(_decode_proc_path(parts[dash_idx + 2]))
	return device_name, MountEntry(mount_point, fstype, os.makedev(major, minor) if major else None, parts[-1].split(',')[0] == 'ro')

def lost_disks(mount_table, block_devices):
	"""The devices whose disk has left the system (a dead NVMe controller, a drive its HBA dropped, a pulled USB disk).
	- A device of mount_table (parseMount) that the kernel says a disk holds, and that neither sysfs (block_devices:
	  get_blocks) nor /dev has. Not one with a /dev node that sysfs does not list (GPFS's), nor one whose source is not
	  directly in /dev (/dev/mapper's devices stay while they are mounted), nor btrfs's /dev/root: a kernel that mounts its
	  root itself writes that, and btrfs's number does not say which disk it is.
	- A device-mapper or md device (LVM, LUKS, RAID) that holds one, or holds a device that does: it stays, and so does its
	  link to the disk in /sys/class/block/<device>/slaves, which then leads nowhere. (An md array that has dropped the disk,
	  as mdadm's udev rule makes a redundant one do, has no such link.)
	Empty where sysfs lists no device at all (a container without it): it was not asked, so it did not say that one is gone."""
	if not block_devices:
		return set()
	lost = {device for device, entries in mount_table.items()
		if any(entry.DEV is not None or (entry.FSTYPE == 'btrfs' and device != '/dev/root') for entry in entries)
		and os.path.dirname(device) == '/dev' and device not in block_devices and not os.path.exists(device)}
	@functools.lru_cache(maxsize=None)  # each device once: with 50 volumes over 200 LUNs of 4 paths each refresh took 4 s without it
	def holds_lost(device):
		disk = get_partition_parent_name(device) or device  # a partition (md0p1) has no slaves of its own
		slaves = os.path.join('/sys/class/block', os.path.basename(disk), 'slaves')
		try:
			return any(not os.path.exists(os.path.join(slaves, name)) or holds_lost('/dev/' + name) for name in os.listdir(slaves))
		except OSError:
			return False  # macOS
	lost.update(device for device in block_devices if holds_lost(device))
	return lost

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
	>>> ent.MOUNTPOINT, ent.FSTYPE
	('/', 'apfs')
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
	# the filesystem type is the first of the options
	options = [option.strip() for option in match.group(3).split(",")]
	return device_name, MountEntry(match.group(2), options[0], None, "read-only" in options)

def parseMount(timeout=0, unanswered=None):
	"""Map device -> [MountEntry]. timeout: seconds macOS's `mount` may go without output (0: no limit).
	unanswered: a dict that gets 'mount' when the mounts could not be read in full: macOS's `mount`'s return code (124:
	the timeout stopped it; 127: not found; any other: it failed), or None on Linux, where /proc/self/mountinfo could not
	be read. What was read is still used."""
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
		# newline: a carriage return in a mount point, which the kernel does not escape, ends no line.
		with open(MOUNTINFO_PATH, 'r', encoding=sys.getfilesystemencoding(), errors='surrogateescape', newline='\n') as f:
			for line in f:
				add(parse_mountinfo_line(line))
	except Exception as e:
		debug_exc('parseMount', e)
		if unanswered is not None:
			unanswered['mount'] = None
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
		# Only a name under /dev/ is asked about: -P hands in every mount source (a share, a word, a path), and stat() of
		# one can hang here, in the main thread, on a server that does not answer.
		return devpath.startswith('/dev/') and stat.S_ISBLK(os.stat(devpath).st_mode)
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
	which has no per-device throughput to read, a device gone from sysfs, an unreadable or short stat, and a partition of an
	NVMe disk under the kernel's own multipath: the kernel counts only the whole disk's I/O there, and its partitions' stat
	stays all zeros, which is not idle.

	The first sample read is a lifetime busy-time average: total bytes transferred
	divided by time spent doing I/O since boot (from the stat time fields).
	That gives an immediate non-zero estimate without waiting for a poll interval.
	A direction that moved bytes in 0 ms of counted time has no rate: None, not 0.

	Later samples are interval rates: delta bytes / wall-clock elapsed since the
	previous sample read (used by watch mode after the first refresh). A counter below
	the previous sample's was reset in between (see _interval_rate): None for that interval.
	"""
	if IS_DARWIN or not sysfs_block_path or not os.path.isdir(sysfs_block_path):
		while True:
			yield None, None
	rx_path = os.path.join(sysfs_block_path, "stat")
	nvme_multipath = '/nvme-subsystem/' in os.path.realpath(sysfs_block_path)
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
		if nvme_multipath and not any(fields):
			yield None, None
			continue
		if previous is None:
			read_throughput = int(bytes_read / read_time) if read_time > 0 else (None if bytes_read else 0)
			write_throughput = int(bytes_written / write_time) if write_time > 0 else (None if bytes_written else 0)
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
	than `older_than` seconds, from an earlier refresh, run, cron or other tool,
	under sudo or not.

	On a dying disk smartctl sits in uninterruptible I/O and can't be killed, so
	starting another one only adds to the pile. Linux only: no /proc, empty set.
	Only a smartctl's cmdline is read (and that of a process whose comm is a
	number, see below): reading another process's can block on its memory (swap
	on a dead disk, a wedged mm lock), and stat touches none. A scan that cannot
	list /proc (out of descriptors) finds none, and --debug says so; a process it
	cannot read (gone, or out of descriptors) is skipped alone, with no line, so
	that scan is partial. A disk it missed gets a smartctl, whose own answer is
	its cell.
	"""
	stuck = set()
	try:
		pids = [p for p in os.listdir(proc) if p.isdigit()]
		boot = _boot_seconds()
		clk_tck = os.sysconf('SC_CLK_TCK')
	except FileNotFoundError:
		return stuck  # no /proc (macOS)
	except (AttributeError, OSError, ValueError) as e:
		debug_exc('find_stuck_smartctl', e)
		return stuck
	for pid in pids:
		try:
			stat = read_text(os.path.join(proc, pid, 'stat'))
			# comm (field 2, the executable's basename) may hold spaces and parentheses:
			# it runs to the last ')', and the numbered fields follow it.
			comm = stat[stat.index('(') + 1:stat.rindex(')')]
			# sudo runs a command pinned by digest through its file descriptor (fexecve):
			# before Linux 6.14 its comm is then that number, so argv[0] tells.
			# smartctl.* too: what a wrapper execs under the name smartctl (Debian's
			# diversion runs smartctl.distrib, whose comm is cut to smartctl.distri), told from a
			# script such as smartctl.sh by argv[0], which is that one's interpreter.
			if comm.split('.')[0] != 'smartctl' and not comm.isdigit():
				continue
			starttime = int(stat.rsplit(')', 1)[1].split()[19])
			if boot - starttime / clk_tck > older_than:
				argv = read_text(os.path.join(proc, pid, 'cmdline')).split('\0')
				if comm != 'smartctl' and os.path.basename(argv[0]).split('.')[0] != 'smartctl':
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
	>>> parse_smart_health(['SMART overall-health self-assessment test result: UNKNOWN!'])
	'UNKNOWN'
	>>> parse_smart_health(['Read NVMe SMART/Health Information failed: Permission denied'])
	'DENIED'
	>>> parse_smart_health(['Read NVMe SMART/Health Information failed: Invalid Field in Command (0x002)'])
	''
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
		if "overall-health" in line or "health status:" in line:  # (not "Read NVMe SMART/Health Information failed: ...")
			# "UNKNOWN!": smartctl could read neither the status nor the attributes (a USB or SAT bridge), so nobody could tell
			return line.rpartition(':')[2].strip().upper().replace('PASSED', 'OK').replace('UNKNOWN!', 'UNKNOWN')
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

# Always 100% used, so there is no space to run out of: images, written once by the tool that makes them (macOS calls ISO 9660
# cd9660), and macOS's /dev. And udf where it is read-only (Windows' and DVDs' images; a stick or a disk can be written to).
ALWAYS_FULL_FSTYPES = {'iso9660', 'cd9660', 'squashfs', 'erofs', 'cramfs', 'devfs'}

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

# Each smartctl is waited for by its own --timeout, from when it started (Task.start_time), not by the refresh's one
# deadline alone: a start waits for a free file descriptor since multiCMD 1.81 (many disks, a low `ulimit -n`), so one
# can start late and be healthy. The deadline stays so that stuck ones do not add up (one in D-state cannot be killed,
# so waiting its --timeout for each would): the longest a refresh waits is the deadline plus one --timeout, and only
# where starts came late. A smartctl that had not started by the deadline is stopped and reads UNKNOWN, unless it has
# already ended with an answer of its own by the time its row is read.
def smartctl_cell(task, timeout, deadline_wall):
	"""SMART value of a disk, once its smartctl was joined until the refresh's deadline. One still running that started
	by deadline_wall (a time.time() value) is waited for until start_time + timeout, as long as multiCMD lets it run;
	then it reads its answer, or TIMEOUT: still running, or stopped by multiCMD at --timeout (return code 124; a verdict
	printed before is kept). One still running that had not started by then (Task.start_time None, or later;
	stop_late_smartctl has stopped it) reads UNKNOWN: nobody could tell. One that has ended, whenever it started, reads
	its verdict if it printed one; with none it reads TIMEOUT when multiCMD stopped it at --timeout (return code 124)
	and UNKNOWN otherwise (one stopped before it started has no return code). timeout: the seconds the refresh was
	given (not 0: no deadline came)."""
	if task.thread.is_alive():
		started = task.start_time
		if started is None or started > deadline_wall:
			return 'UNKNOWN'
		task.thread.join(max(0.0, started + timeout - time.time()))
		if task.thread.is_alive():
			return 'TIMEOUT'
	# it ended: it may have answered with no verdict (RAID HBA, unsupported device)
	return parse_smart_health(task.stdout) or ('TIMEOUT' if task.returncode == TIMEOUT_RETURNCODE else 'UNKNOWN')

def stop_late_smartctl(smart_infos, deadline_wall):
	"""Stop each smartctl of smart_infos that had not started by deadline_wall, the refresh's deadline (a time.time()
	value): a start still waiting for a file descriptor is skipped, one that started since is killed. Called as the
	deadline comes, before the rows left are read, so each of those reads UNKNOWN and none starts meanwhile."""
	for task in smart_infos.values():
		if task is not None and (task.start_time is None or task.start_time > deadline_wall):
			task.stop = True

def smart_disk(device, block_devices):
	"""The disk whose SMART the row of device shows (a /dev path: the device's own for a whole disk, its disk's for a
	partition), or None: the device has no disk (tmpfs, a network share), or its disk has no /dev node here (a container
	that sees the host's /sys: smartctl has nothing to open there, even when the partition's own node is). block_devices:
	what get_blocks() listed. get_drives_info asks it once for each device that has a row, and starts smartctl only on
	the disks it answers, so a row reads every smartctl that starts."""
	has_node = is_block_device(device)
	listed = not IS_DARWIN and device in block_devices
	parent = get_partition_parent_name(device) if has_node or listed else None
	return parent if parent and is_block_device(parent) else None

def hidden_before_smart(mounted, rate, size, active_only, show_zero_size_devices):
	"""True when the row of a device is dropped on a value that is in hand before any smartctl starts, so that the row
	reads no SMART and its disk needs no smartctl for it: an unmounted device (a mount's size and use come from statvfs,
	which can hang, and one that failed stays shown, -A too) that -A finds idle (rate: its (read, write) throughput, as
	read this refresh), or whose size sysfs gives as 0 (hidden unless --show_zero_size_devices; None: not read, as on
	macOS, where diskutil gives it). Not -F, which needs lsblk's answer: waiting for it before the starts would hold
	every smartctl back, and a hung lsblk would make each refresh up to one --timeout longer.

	>>> hidden_before_smart(False, (0, 0), 512, True, False), hidden_before_smart(True, (0, 0), 512, True, False)
	(True, False)
	>>> hidden_before_smart(False, (0, 5), 512, True, False), hidden_before_smart(False, None, None, True, False)
	(False, False)
	>>> hidden_before_smart(False, (0, 0), 0, False, False), hidden_before_smart(False, (0, 0), 0, False, True)
	(True, False)
	"""
	if mounted:
		return False
	if active_only and rate is not None and rate[0] == 0 and rate[1] == 0:
		return True
	return size == 0 and not show_zero_size_devices

# At --timeout 0 (no limit) a smartctl of an earlier run or another tool counts as stuck once it is older than this, in
# seconds: smartmontools' own limit for one SCSI command (SCSI_TIMEOUT_DEFAULT, which "should be longer than the spin up
# time of a disk in JBOD"), and the kernel's default for an NVMe admin command (from their source, not measured on a disk
# here). What statblk itself starts at -t 0 is still waited for with no limit.
STUCK_AGE_WITH_NO_TIMEOUT = 60

def start_smartctl(block_devices, timeout):
	"""Start smartctl (start_smartctl_on, which takes timeout) on the disk (smart_disk) of each of block_devices (any
	iterable). A device whose disk has no /dev node here gets none. get_drives_info does not call it: it decides the
	disks once, for the starts and for its rows (smart_disk), and calls start_smartctl_on."""
	block_devices = list(block_devices)  # an iterator would be used up by the first pass, and smart_disk looks in it too
	listed = set(block_devices)
	return start_smartctl_on([smart_disk(device, listed) for device in block_devices], timeout)

def start_smartctl_on(disks, timeout):
	"""Start `smartctl -n standby -H` on each of disks (a /dev path, or None: no disk; a disk twice gets one) that has
	SMART, every one in one multiCMD call that does not wait: with --sudo (multiCMD.set_sudo) the only call that runs under
	sudo, so a refresh signs in once (one `sudo -v`), and no call, so no sudo, when no disk needs one. Returns {disk: its
	Task}, None for a disk where a smartctl older than timeout (STUCK_AGE_WITH_NO_TIMEOUT at 0) is still running
	(find_stuck_smartctl), which gets no new one."""
	smart_infos = {}
	to_start = []
	stuck_disks = None
	for disk in disks:
		if disk in smart_infos or not has_smart(disk):
			continue
		if stuck_disks is None:
			stuck_disks = find_stuck_smartctl(timeout or STUCK_AGE_WITH_NO_TIMEOUT)
		smart_infos[disk] = None
		if os.path.realpath(disk) not in stuck_disks:
			to_start.append(disk)
	if to_start:
		# max_threads=0: all at once, as one call each did (a call that does not wait runs one at a time by default)
		tasks = multiCMD.run_commands([f'{SMARTCTL_PATH} -n standby -H {disk}' for disk in to_start], timeout=timeout,
			max_threads=0, quiet=True, wait_for_return=False, return_object=True)
		smart_infos.update(zip(to_start, tasks))
	return smart_infos

def get_drives_info(print_bytes = False, use_1024 = False, mounted_only=False, best_only=False,
					formated_only=False, show_zero_size_devices=False,show_squashfs=False,pseudo=False,tptDict=None,
					full=False,active_only=False,output="all",exclude="",
					filter_patterns=None,invert_match=False,match_devname_only=False,timeout=None,
					debug=False,cut=None,unanswered=None):
	"""Rows of the table, header first. unanswered: a dict that gets, for each command that did not answer in full
	('diskutil', 'mount', 'lsblk'; see CUT_WHAT), its return code. `mount` is always recorded (on
	Linux as None, where /proc/self/mountinfo could not be read), `diskutil` when a column it fills is collected, `lsblk`
	only when FSTYPE, UUID, MODEL or SERIAL is collected, or -F. 124 the timeout stopped it (or it was still running at the
	deadline), 127 not found, any other it failed. cut: a list that gets the name of each command the timeout stopped (as
	in 1.62; unanswered has them too).

	-F, -A and the size filters drop a row only on a value that was read: a SIZE diskutil or sysfs did not give is not
	a zero size, a blank FSTYPE whose source did not answer in full is not "no filesystem", and throughput not read
	(macOS has none to read) is not idle. Such a row stays, with SIZE, FSTYPE, READ or WRITE blank. A pattern is matched
	against what was read, so it can still drop a row whose value was not. A mount whose statvfs failed stays
	too, with SIZE blank and FSUSE% ERROR (one that hung: TIMEOUT). One that another mount covers or hides (Linux, a filesystem on a
	listed disk, not btrfs) has SIZE blank and FSUSE% N/A.

	A mounted filesystem whose disk has left the system (lost_disks) has its row too, with SMART UNKNOWN: its FSUSE% is
	what the kernel remembers. A volume on such a disk reads UNKNOWN too.

	smartctl starts only on the disks of the rows that survive the filters known before the starts: -M, a -D pattern, -v
	with no pattern and, for an unmounted device, -A's idle and (on Linux, without show_zero_size_devices) a size of 0
	leave a row out first (hidden_before_smart). Any other filter (-F, a pattern without -D, also with -v, a mount's zero
	size or idle) drops a row after its SMART is read."""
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
	# lsblk starts before the smartctl commands: their starts wait for a free file descriptor, in line, and one queued
	# behind hundreds of them could miss the deadline and leave FSTYPE, UUID, LABEL, MODEL and SERIAL blank. It needs
	# no sudo and runs on a thread of its own, so the sign-in in start_smartctl_on (the deadline is placed after it) does
	# not hold it.
	if (not IS_DARWIN) and LSBLK_FIELDS.intersection(collect_fields):
		lsblk_cmd = 'lsblk -b -n -p -o NAME,SIZE,FSTYPE,UUID,LABEL,MODEL,SERIAL -P'
		lsblk_result = multiCMD.run_command(lsblk_cmd, timeout=timeout, quiet=True, wait_for_return=False, return_object=True,
			use_sudo=False)
	# The devices that get a row, before any smartctl starts: what leaves a device out is known here (-M, a -D pattern, -v
	# with no pattern, and for an unmounted device -A's idle and a size of 0: hidden_before_smart), and its disk gets no
	# smartctl unless a device that has a row reads it (smart_disk). Any other filter drops a row after its SMART is read
	# (a pattern matches it too; -F needs lsblk's answer, see hidden_before_smart). A row waits for every smartctl that
	# starts (its --timeout, or with no limit at -t 0), so none is left running when the refresh ends but a stuck one.
	mount_table = parseMount(timeout, unanswered=unanswered)
	lost = lost_disks(mount_table, block_devices)
	target_devices = set(block_devices) | lost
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
	if mounted_only:
		target_devices.intersection_update(mount_table)
	target_devices = sorted(target_devices, key=natural_sort_key)
	for block_device in block_devices:
		if block_device not in tptDict:
			if IS_DARWIN:
				tptDict[block_device] = get_read_write_rate_throughput_iter(block_device)
			else:
				sysfs_block_path = os.path.join('/sys/class/block', os.path.basename(block_device))
				tptDict[block_device] = get_read_write_rate_throughput_iter(sysfs_block_path)
	# each device's throughput, and the size of an unmounted one, are read once a refresh, here, as -A's idle test and the
	# size filter need them before the starts (a throughput sample read twice would be the rate over the moments between)
	rates = {}
	sizes = {}
	if invert_match and not filter_patterns:
		target_devices = []  # -v with no pattern keeps no row, with or without -D: the table is the header alone
	else:
		rates = {device: next(tptDict[device]) for device in target_devices if device in tptDict}
		if not IS_DARWIN:
			sizes = {device: read_size(os.path.join('/sys/class/block', os.path.basename(device)))
				for device in target_devices if not mount_table.get(device)}
		target_devices = [device for device in target_devices if not hidden_before_smart(
			bool(mount_table.get(device)), rates.get(device), sizes.get(device), active_only, show_zero_size_devices)]
	# whose SMART each row shows, decided once for the starts and for the rows, so a smartctl that starts is read by a row
	# even if its device is gone by then
	smart_disks = {}
	if 'SMART' in output_fields_set:
		smart_disks = {device: smart_disk(device, block_devices) for device in target_devices}
	smart_infos = start_smartctl_on(smart_disks.values(), timeout) if smart_disks and SMARTCTL_PATH else {}
	smart_status = {}
	# One deadline for the whole refresh: a smartctl stuck in D-state on a dying
	# disk can't be killed, so waiting `timeout` per partition would add up. It starts
	# once sudo has signed in (start_smartctl_on), so a password prompt takes none of it.
	# deadline_wall: the same moment on the clock of Task.start_time (see smartctl_cell). Read first, so it is never
	# later than the deadline: a smartctl that starts after the deadline, before the deadline's stop (stop_late_smartctl)
	# comes, has a start_time after deadline_wall and is stopped; one the stop finds still waiting never starts.
	deadline_wall = time.time() + timeout if timeout else None
	deadline = time.monotonic() + timeout if timeout else None
	late_stopped = False
	macos_info = {}
	if IS_DARWIN and {'SIZE','FSUSE%','FSTYPE','UUID','LABEL','MODEL','SERIAL','DISCARD'}.intersection(collect_fields):
		macos_info = get_macos_diskutil_info(timeout=timeout, unanswered=unanswered)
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
		disk = smart_disks.get(device_name)
		if device_name in lost:
			device_properties['SMART'] = 'UNKNOWN'
		elif disk:
			if disk in smart_infos:
				if disk not in smart_status:
					smart_info_obj = smart_infos[disk]
					if smart_info_obj is None:
						smart_status[disk] = 'TIMEOUT'  # an earlier smartctl is stuck on this disk
					else:
						smart_info_obj.thread.join(_remaining(deadline))
						if not late_stopped and smart_info_obj.thread.is_alive():
							# the deadline has come: no start still waiting for a descriptor goes on (any disk's)
							stop_late_smartctl(smart_infos, deadline_wall)
							late_stopped = True
						smart_status[disk] = smartctl_cell(smart_info_obj, timeout, deadline_wall)
				device_properties['SMART'] = smart_status[disk]
			elif 'SMART' in output_fields_set and not SMARTCTL_PATH and has_smart(disk):
				device_properties['SMART'] = 'NO SMARTCTL'
		elif 'SMART' in output_fields_set and listed and has_sysfs_device(parent_name or device_name):
			# a hardware disk that sysfs lists but this system has no /dev node for, nor for its disk (a container that
			# sees the host's /sys): its SMART can't be read, and a blank would count as healthy (as in lost, above)
			device_properties['SMART'] = 'UNKNOWN'
		# -A drops a device only on throughput read as none (one not read, as on macOS, is not idle), and keeps a mount
		# of it that failed, below
		idle = False
		if device_name in rates:
			read_bps, write_bps = rates[device_name]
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
					usage = get_statvfs_use_size(device_properties['MOUNTPOINT'], timeout=statvfs_wait,
						dev=mount_entry.DEV if listed else None)  # (GPFS's number is not a listed device's)
					not_read = 'TIMEOUT'  # statvfs gave no answer in time
				except CoveredMount as e:
					debug_exc('statvfs', e)
					usage, not_read = None, 'N/A'  # out of reach: no use to judge, and no fault
				except Exception as e:
					debug_exc('statvfs', e)
					usage, not_read = None, 'ERROR'  # statvfs answered with an error
				if usage is None:
					if idle and not_read == 'N/A':
						continue
					# A hung or failing mount: always show it, it's what you'd want to see (-A too). No size was read,
					# which is not a size of 0, so the row stays and FSUSE% says why it has no number.
					device_properties['SIZE'] = ''
					device_properties['FSUSE%'] = not_read
					output_list.append([device_properties[output_field] for output_field in output_fields])
					continue
				size_bytes, used_bytes, avail_bytes = macos_use_size(usage, macos_info.get(device_name, {}).get('SPACE'))
				if idle or (size_bytes == 0 and not show_zero_size_devices):
					continue
				full_by_design = mount_entry.FSTYPE in ALWAYS_FULL_FSTYPES or (mount_entry.FSTYPE == 'udf' and mount_entry.READ_ONLY)
				device_properties['FSUSE%'] = 'N/A' if full_by_design else df_use_percent(used_bytes, avail_bytes)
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
				# lsblk's, else sysfs's, read with the other filters' values before the starts (an unmounted device)
				size_bytes = size_dict.get(device_name)
				if size_bytes is None:
					size_bytes = sizes.get(device_name)
			if size_bytes == 0 and not show_zero_size_devices:
				continue
			device_properties['SIZE'] = '' if size_bytes is None else format_size(size_bytes, print_bytes, use_1024)
			output_list.append([device_properties[output_field] for output_field in output_fields])
	if filter_patterns and not match_devname_only:
		output_list = filter_rows(output_list, filter_patterns, invert_match)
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
	loop, zram or device-mapper device has no FSUSE% and no SMART; FSUSE% N/A is none). The table decides, whatever the filters are or what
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
	elif checked and all(row[header.index(field)] in ('', 'N/A') for row in table[1:] for field in checked):
		reasons.append(f"no row holds a value in {' or '.join(checked)}")
	return reasons

def cut_note(command, timeout, returncode=TIMEOUT_RETURNCODE):
	"""The stderr line for a command that did not answer in full (see CUT_WHAT), by its return code: 124 stopped by
	--timeout (or still running at the deadline), 127 not found, any other failed; None: 'mount' on Linux, which is no
	command there (parseMount).

	>>> cut_note('mount', 2, None)
	'/proc/self/mountinfo could not be read: mounted filesystems may be missing, or listed with no MOUNTPOINT or FSUSE%.'
	>>> cut_note('mount', 0.5)
	'mount was stopped by -t 0.5 before it finished: mounted filesystems may be missing, or listed with no MOUNTPOINT or FSUSE%. A larger -t gives it longer.'
	>>> cut_note('lsblk', 2, 127)[:53]
	'lsblk not found (it comes with util-linux): FSTYPE of'
	>>> cut_note('mount', 2, 1)
	'mount failed (exit 1): mounted filesystems may be missing, or listed with no MOUNTPOINT or FSUSE%.'
	"""
	if returncode is None:
		return f"{MOUNTINFO_PATH} could not be read: {CUT_WHAT[command]}."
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
	# Where the program that started statblk ignores SIGCHLD, so does statblk, and the kernel drops each command's exit status: all of
	# them would count as ones that worked.
	signal.signal(signal.SIGCHLD, signal.SIG_DFL)
	parser = argparse.ArgumentParser(description="Gather disk and partition info for block devices.",
		epilog="READ/WRITE: the first query shows each device's since-boot average (bytes / time spent on I/O, idle time left out), i.e. its typical work pattern, not a real-time rate; later watch refreshes show live rates (a device that /sys/class/block stops listing for one refresh starts over with its since-boot average when it returns).")
	parser.add_argument('-j','--json', help="Produce JSON output (list of rows, header first)", action="store_true")
	parser.add_argument('-J','--json_objects', help="Produce JSON output as a list of objects with numeric SIZE/READ/WRITE (bytes) and FSUSE%% (percent)", action="store_true")
	parser.add_argument('-b','--bytes', help="Print the SIZE column in bytes rather than in a human-readable format", action="store_true")
	parser.add_argument('-H','--si', help="Use powers of 1000 not 1024 for SIZE column", action="store_true")
	parser.add_argument('-F','-fo','--formated_only', help="Show only formated filesystems", action="store_true")
	parser.add_argument('-M','-mo','--mounted_only', help="Show only mounted filesystems", action="store_true")
	parser.add_argument('-B','-bo','--best_only', help="Show only shortest mount point for each device", action="store_true")
	parser.add_argument('-A','-ao','--active_only', help="Show only active devices (read/write activity since boot on the first query, during the last interval on later watch refreshes; a device that /sys/class/block stops listing for one refresh starts over with its since-boot average when it returns); rows with no throughput to read (macOS, -P, or bytes moved in 0 ms) and mounts that fail (FSUSE%% ERROR or TIMEOUT) stay", action="store_true")
	parser.add_argument('-R','--full', help="Show full device information, do not collapse drive info when length > console length", action="store_true")
	parser.add_argument('-P','--pseudo', help="Include file systems that are on no block device as well (tmpfs / nfs / cifs / zfs etc.)", action="store_true")
	parser.add_argument('-o','--output', help="Specify which output columns to print.Use comma to separate columns. default: all available", default="all", type=str)
	parser.add_argument('-x','--exclude', help="Specify which output columns to exclude.Use comma to separate columns. default: none", default="", type=str)
	parser.add_argument('-t','--timeout', help="Set command timeout in seconds (default: 2; 0: no limit, but a disk reads TIMEOUT while another process's smartctl on it has run over 60 s)", default=2, type=float)
	parser.add_argument('-w','--watch', metavar='SECONDS', type=float, default=None,
						help="Repeat output every SECONDS (watch mode). Equivalent to a trailing integer positional.")
	parser.add_argument('--check', help="Health check: print the rows that need attention, and exit 1 if one has a problem (SMART failing, FSUSE%% >= --max_use, hung mount), else 3 if one could not be checked (SMART unreadable, FSUSE%% ERROR), if nothing could be (-x leaves out FSUSE%% and SMART, or the filters leave no row, or no block device is listed, or no row holds a value in FSUSE%% or SMART: said on stderr), or if a command that can hide what is checked did not answer in full, or the mounts could not be read (named on stderr); when all is healthy, print nothing (-j: the header row, -J: []) and exit 0", action="store_true")
	parser.add_argument('--max_use', metavar='PCT', type=int, default=90, help="FSUSE%% at or above which --check reports a filesystem (default: 90)")
	parser.add_argument('--sudo', help="Run smartctl as root with sudo, needed for SMART on many systems: one sudo -v a refresh; lsblk, diskutil and mount run as you. Where sudo cannot ask for a password (cron), run as root or as a user whose sudo rules are all NOPASSWD", action="store_true")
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
	if args.filter_patterns:
		# before anything runs; a check that cannot say what to check could not tell, and 1 is a problem found
		compile_filter_pattern(args.filter_patterns, CHECK_UNKNOWN if args.check else 2)
	if args.check:
		if print_period > 0:
			parser.error("--check runs once and can't be combined with --watch or a trailing interval")
		# Show why each row failed; -x SMART / -x FSUSE% turns that check off.
		if args.output != "all":
			named = {x.strip().upper() for x in (args.output + ',' + args.exclude).split(',')}
			args.output += ''.join(',' + field for field in CHECK_FIELDS if field not in named)
	multiCMD.set_sudo(args.sudo)
	# A terminal is redrawn in place (one write, so no flicker); piped output and JSON keep every refresh.
	terminal = sys.stdout is not None and sys.stdout.isatty()
	redraw = print_period > 0 and terminal and not (args.json or args.json_objects)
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
	# where its answer is the check's input: mount lists the mounted filesystems (their FSUSE%, with -M the rows, and on
	# Linux those whose disk is gone: lost_disks), and a pattern (not -D) matches any cell it fills.
	patterns = bool(args.filter_patterns) and not args.match_devname_only
	def cut_hides(command):
		if patterns or (command == 'mount' and (args.mounted_only or not IS_DARWIN)):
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
				# cut to the width only of a terminal it is written to (multiCMD would take stdin's for a pipe), or where a
				# program that shows it on one says so by COLUMNS (watch)
				table = multiCMD.pretty_format_table(safe_rows,full=args.full or not (terminal or os.environ.get('COLUMNS')))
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