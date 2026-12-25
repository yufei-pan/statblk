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
	if tuple(int(x) for x in multiCMD.version.split('.')) < (1, 83):
		raise ImportError('multiCMD too old')
except Exception:
	import sys,types,base64,zlib   # noqa: E401
	multiCMD = types.ModuleType("multiCMD")
	sys.modules["multiCMD"] = multiCMD
	_SRC_B85=r'''
GhUEUl$D)T[NPA"I"hC6<8B)*-:F'?XY+9HYL?NaC=6gC/@d[-NM]6C6CT0%"DM):<.D7IoK5G<Si<&RR$[#_Ou[;/!(]++X1E4%+qTS'`/,-T:7UE)T
01bllNcUli^(;'f3Va$/shLB>/f$,\_a^"c/gu.:ZM!A@PqJYGs'sE+,WcT=jH4+A5b#qV>K$gT24Ho]j<8M!rgs8lcjH10B9,'jt^8Go(@76>fY#C?K
Z<rA#ZuNSED!PmrhXRj0H0sN8\D*L(BbrZ+,V5mJ1M1SE+6!Qe,fmrP9#6i[U!JlgZ5b+&Cb%B'\PYHaSG\S$mEf2-[5Wj]6PNpA!1kC%gTI5@o=hHub
OEXg`SVR'iX)m^mjP6J&PQ0j?gM5E#E28)qRQ5-<u-%9Cl1riA'?qdOUa#4l</r=D@gleZ6%SLBjPS*O'\%ck)\S\nhOR/-Yh1<I[V\a9$BW-'cn0ZdC
cp+cM2ZVV+];sWFP\S3_?mUWkq!?f8;a_CJ)o@M[%PAd%'^H[0iHLg'@&:#;.JArqgL,9N,h>d])\"!;?]`tFM39B&TO69_BMNZN"/6`1,2!B.5pK>kc
1'L78b#@WJM][F23Qn!X5!)MlUYaCbL]+!cro]Yo]j30s3Wr=&o]ETIrQd,lT$pNMJ,K5VZjFnT)ZMEnY%n\)9KjDl.F(75mR=8ERobZCr,@%L^%u6Mc
2eb`X(%ZU_4*C$E;1O3]GZ\i&c@>KB9/[uKZ7?uQnmB;Vo;*0.6I)Y/gj)Mc1;BPA1<qQPG`n(D^J''L,fa%GS1aLG.uU8+dV8aWA/u*]mbEXqW.1ij/
:Ro(XHDMYP'@AqV`f?i1DEKY+34TqBC:^q!@mBOh1GhZC&H*PhYF85/09Ec7hofm<Dt"XmG+*Hhl[njGtb6p0rE7VeNA=QGj)ZmIu\#gT),dN_a*S?bL
^_Z3JHA"KO_Fs7lEYZemurPm5p&YFhAV4SeLr,sa+9WG$JQa5\Q3JZ]Dt+jP2??'fK&Z?:NA"qZI(l,e-&:L5(I0g>R+gXA@h]"_C\ft`KU*1(/#X&+^
,U-p'7r"EDtRn=0-V[KnD:VV;n]ie2/h(mlh/rFA!F8]]*VU5F<H1tojRDL]ha2=YaHoOn^45s=d)>>9\H@cOc4Q.q2d\O*soS'8j11->mGfa+7e+>a^
$?Q^1*U'Kpg$.G:o<[YEeEueJGL*="o^b##n'+>N<kL'SokIaGFc-<%IIlgEP98e!I1as_8]S`p7W0(2dc\eB:;[nZqkHs8i/e1q<!.X-Cu2#;@^6;ci
'>2<ol;cLY9:][e)8\ae1FaCJCJk+"oq.]r-!X4^)ep[nrR;:+%6bN6-.+Xq/r6IE6C4Lj^ni&^\`Hhe34;D[e!2oD'i(0/e;')H!C,ePlka?-9keNH*
[c?SO<R]5j%K-BQKWgg)n2"_7"RTU28lbAY/K(q;bg@MZGZVM#->2kP??N-WOGc<=#XJ^=fY*D8A?M;>:F3g!t,3s0fE'J(91$dM/;BU#uEKM/Z((["d
HhF=s60_1M^g3_;Mg'CK;ocV3(6=$)3.m<90%,0UBlNIXX'A_Q&"#1T6m\if2Xo@5l)3WXk;_2]FV%^<C,?eYoO:LI!B!Z1-m!JuEK9b-ZJF<H?I'E^4
EJQr2KbKJ"PPm:/3\.L!;:@C$1[\<Ae)t<_USTZ@4iY2SQQ#5\M&95>2%Qnq^S@*=/O8gDWE+\cK5l3/*mJ1eom;fh+16CJ^n^CqVSAB5omHd`"_7%QZ
HX+#NA=]m.T*2=i\:D<?H`cl..+[WikF<+&3(lu2@V%Fp%WO/IUUI8D'NZN?*^<3k0^gb)PadE#Ppko#M"Zs3/9q10<`YI(!cW07ahp6DoihF?CZM.RS
Xo^."&e[en[$^:`fc@gZ]jRWqtf=F/Wr3O@AKZKBi3(8?+<EuJ8diSe?4rt_Sqh(Yd@$]K*mSG@a'nf]B7n@Z'ERlGBnpJ*jZAUQpg!akiMbf1V)#%QY
4A\]m>/*<4>YV,(AY*aW+-RI0Ofr@tc0NK5IpHA6B2njpX6"X".TGU'0Abns7GeJ.d-9j8,HHF!BPXEk=nu,P)8KC0l0^?M<K<4/D>\V.I`O3gj@Z<Kf
3%r?d/_<m[4t4=^DX`F&59>A:P">^PpmBRYj**r>^6<_#"Zf2ad3^+G9hA\91ZH8TOU1rS@o5SY+bJSLES(\rI47Kts`"+b%q].f9)0X-Y(D`.V\1Q:E
/^IU*gbU15#'PT4^*h$C@8Y-qB*$><93k[Im$jaNVh8V$ZWc'@-qIC&mA_((7"k#:-NbD8hNd[_lJ-Iq:,G<<fqPJZGdST>BejJ1PI=[O[)lsE,3,Ph/
+P,V?iYfnC:mTKu&n%RZV?t0Zn.h?CR'TC2nN5OTn1\q0X(KFQN)KK^?ZFQ38'H6s^7;i1c,-8'WCQ^m1?)s%P)r&+bo<t&bsP0jR4HErN,-.9+M=)si
b^`:fl(.p\dk:q(3k%2Nhp4QG\%>Qh%J$UmRf=[#58?0],f@*LR%.Xjud(biXN[Cn"N9,ZiTfPPO*<7Ut*>S^81@pgk>;:%62s%k94i"#R3`^rl.`*"#
uq8ANH>%8<:peC^_9*ZlS"&C:S17BC-WfFW2V3YdX!DZ[j3\hlo+dd\5N>G0k+;f+TP9l-=Uc*OTgk^MK7+4Hfq<rO8ip@">U9FX^RM2,Z>b3:JZ=e4p
o-m@]+#g,,<.<cFk+LA6?(at:ha(j-:$JOp0Zs(PUe-qak^LM%r\17lg##dECPb=r;@g&Mu;Fci#0^a\k*r/2ZT(\&2gE*A)6"b52@3W;e*f6GYrVeqh
HjUI[@'e5-@WYd7DV4*c$M5?)3.ZceaHBPipP\L,`D6Dq:l:g/dH,7X%qTB2t:5XO3-fPn?q;k"Z5,H#a+?`<XQP63"WVl&NTRV6H:>q,QnA1.b5-PT?
/="&Ro6EMPE@<HObU)p$'ni!fJfP*816G0s"=Nu.V#^Q(O1&_rD%+f/2pAh3_nrRM-mh#=AQiYq)ms@HQ@OhI#G9g!KmA!P>p/L%HQqF+i8@OMYQ8A>;
R?2o_V9$D@Z@Iiq[AoL)`3$0N[HNUCP*t%oOWnrP1%u\$+!-1Yq=W5b]fmJe.8((_%eTsjnXB-Ua2$O(emB-Tg0o63:MX<q/m6YM$W$t^PUE<#>3Y4qf
/kQ1+:di8Dk1O94Wcj)A5'U;'C"BfY(J*1bKT`,`FdI$S$CN$'^GsfSkQ(!"M5o[+hLRMmVHp$%3;qrE)9*<ngFXKbZaEH\mg0%Wo@o5sWFl,h`80h-`
bpaWa!9rq./rGaBipfk!?;C+$mN.J,]6Wil,1;<<`q8Lc1n/:N$M%@bV!cT,6k;HG-G\pCTK/ftl4Mn/8[g=WQ6D@N*:8rf%EUeOX^\jj7kC[.5$5Oii
c_^$pA(mt7M`BQ]3TY?X+QWXTp@Z$m:W!Jt/knk<k;]tX'ba0&C+ELu`M6l-Chuk6,TVIaf/0a=Af86itbX]l5V1"5VUDTD2RNqe7kIqBlqJ*YM[1b[K
Mu:8GgV`=+a1r'==P_)[iD_h1BqeU=A\\44.im]N&mN.;3Po_r4>VApKnPN9r%dUFq[]0NKdDaQ6%U1`qJ54ad-*+EO%5`SMao(Tm$m*1(#bUi])g0"I
Cb7CBVmLrV*alOgla)be<XkJYUnb:VGSPKZm2<5ORGq3o6du$NU3<Ait#R:5LDekpS@<ceOu\LTB]qu;rbU8@51O]abC;<JgLM\4J"%_eI*p+L2.Tn-E
%_f"do&jO:L]U'hU))<K<pNc,mGY!(_/qQRqK,MkOs6^q)hXr&.fecFd0)R#T^T1UQYc*SWehh3ca_cW`548R&+IK4G4-o;4EP>g#Cnap=K0K81HF(@k
Ese$W[mibk7[]Y0\F+s4!DCd,f'_7)[p-a;]iC]mtC+[`)O/d8/>eTD`)]jMDe+!momC&)@KSP5?b#;56$Hqup=Ga4>_rm6VF=$C_+%_^.Hk?Q5,8c9l
lkn)%Jq^XYebC7<K2?ahf0>0Zoge9?la]k=ZO.@BZZQm8M-A>TYS:T$FC/<Ni[C@2t(ehpWX:8U7c(4%E2@r&%W2.@.U8LGjRZFZHYgt)$B]c,Bq/ecK
5<b_&0(1scP:8kMR:2C$bmQHLh(X*e3CrY8AgAL=`IaF\q(B@OCc>B;i3-h<Ws^q(7Lkr5("Nt]Im-LMrF";:pB7u>-=AD&&dc)$\t#H5q$E(N?79/dM
P@"/U4/=sV!6AGIM&I=2/HL?Bmr`""[5<<Q%]f2Es6QV+,mEaTKD"<:huat=n>H__u]-2P^ksu$UC:T*^k<cU3W-bQ`=ZhD0bA"=%sJt`(J54p4W7)QR
?IO7+qcJB:,_.R^%Yt))M?7TkFg(KNq&(^!Q]<Hm@WE#"%4ag*.^a/l+'WL;V]\9lMu#RKdpV$ek@"X^,n8Zt0PA_=hK?ZPq[s-+?_Q9<i<>#RBO=\mE
8$J]5C>@DYoJ/e4]7$oqrT$E=8\%LaX@(A!(:LO!""O<LM$U0+9@Rh]^E>qoYLAU+*:9n]IWV[J$lC7W\.%l(1obahY>GX-pKD*o($q#INdG9Ptd'rk>
sfUHD]@DN>i;\Ymb;mSU`C"f<clLis#^6[t.<4ea7JiE"g_]A2Ba#dCC#<m:ggP>e(n:uNHYA$2+!q5*!E7=^gN3A1(Q!+tcC1RgWO?j\g:"7N';92`-
c:4q9AH"&3bOL9R;X3lM:R\LJmXp),E3K"plN!$_q/UeP>'ZeH+-JiT([.`bH#D8mOH.E\.,NoO*Xo:#%bB=,O$@Q(0qt&[4Lb5uA_`8&8kIYaF;kc0Z
'\E6Q4]sa7qdj.rZEYU-`tIMs*/SH*Xh:E*%K;NHre]8>Oi/F=@FYA@[.n8#i)^7Du?ST!24?c%Z+1`=WtmT]#/I;bI@<,A[)m8W$fd-Jd&B^EgR7^g<
H-7%bP*f+pb,B^@Y,uqWT&n4TGB?BCs_,=^W:P\b<D!.Zte5!arY+SjG6jSp^D:n,-goZXEOf0&GnIQ=4=2(lXjF@l1q_XuUiOr:oOHX6b=]I<&qD>1V
"-?G:[Xm.f,3+RVZ_21>B$oh54[Jl:NPA8%Y:+5s&B6X"H:SBh:#F4W^O8B37q([>HI@,34?:uMJc=IA4TLrA_+N:<7XR0*Lu8-X>-F]+>/2o^`2YF^A
K+IZV2UBYI\=p%ilhB?RlMjQ2Vo69\-ica?@_P$*]Aj'&+hn$^#.U>b3'Wug_KNtZPO.nCnM<Slf(t,HmI.tIuFj,aoGe"`BaIL-Mo[$0$e(K*TW#QM0
=^YFu<S+3K,,PF[692#i+=n:tquVQdM;&$q0tCRD_sXr2Xuu'Wgd<qt]>\6JJ+1YP6/us1]pKdhaC3CtXrG?ND?p#_'f96&_SIPcG.Zm%h;c*iRL?e?&
dF)tCZW+>bia%AVnGZ.-Hl4J21o@Zq]G-XIdGt\a3MrDh$MkC3mYrE8uH)=T\BcIB%er:"$8W'aetRC;?=G+U^%+/S5&[f7S9/JJTLd(oI>=cD&,L&rp
&/E5tZVQ#K)gVj?uMbV8&/u?k!&G!2L%Y<"@!2&7QiR6J_l#Ekkh,Kt0cQ*P8k(:*?`("u0q0bP/5@/TOq$XY\S+*O_[e"po<LQd";s;\;ao$^*7GI=j
D(EuQQY"?E9]qB"pSE]AE+c`lp1D8,o4P),'3n,03//P!:[8cM1ZG<su7^#.\M-/u%?(V<+I_b%CumF"gb%Xj+NU&f])(&&@b(ZY4Km2r23L>TN9%dAr
52\t?q:%A/$`Hk'f<55\OIiIe(0e#&@0S5:jR^8_?TK1>bbBYrqVYPKfH5Sn'RO"7KZa6B*I.8sP1-H-o@TkuoN'piik`C]O0Ct9T7j9@V1>BcRV&JE.
b\=qgZ4-U=[ImYSK;>0]=^-adB+nD97\bQ:%IMs5nfPTH-30q725VWQK?;HWh?a+U%6:*aPb_e*;*Z3mn9MhH1m/&gnjnICiD&\_[;YKR<B%ppRe=`'e
0s:lef+!R9l]5b7O:hS0[XAZk0n-G=`P#AI9V8h'M9@T!T/+/I$^<0F?*hO1+u7BRLW8!r=nK-.H_[R-X^tBdSg_'&LR(j^Sq[]$;MpqiH)RJ[Xko3O:
i8\777kiokKXqQdFQ;1iR$SpCK.U:`^i0;lXFPAYtEKU1utRI8L!&R@="j!s\MFh(jmL)QbZl<G]7E,d?%4TJ70-qbc#gdQLqEIa>]F@HoV0*.![*'K"
!E$ciT!`;UB?k`=/&IUPYdH;n`&$UWC:@F9h_\VRa$>oC.R9[FdaWlk>/eVo.77]L^Z\UpdGYS\QrY5@H*>Q'(5kU=""Ke<h%a#c?oW?9;T:r"Hf%.0P
^p)qYOnT4*#L5f@&e6q:DV%^W<C:_!"Fs+M?6S3YB.[u]pH>dNmD</CdSK6U5DoF*[;=U&u;1(]a/,CQPOhNQNLl]b(;Bg(,pkuXQ^BQL)3ao5M`EXOR
MdkbL[>XIu&,DO[(X-g0gptWg'WW4)>Z@r%*E.`;.&o$[S=cGt?"1lWVLrpqPU)=,b[j+#+$i_D0f1IT@ZD8qSX%o62G/!4bV]oPm"TeP<bO+m)4h\#T
BAm)99P'CbjtL+c/r3qJ9b++^Eku%48FW;WLUMHF*MND@:n>.aqZ1\"U6H.'HRL>=8fbV=\smAbdLAF\73Il7iVC7;UGP0rd7qoVmN>Ecn#=_*#(J)+M
q<'WhKFHK8Soj5/`^2(=4tf6em%\lTM&aLWDnFrJ\s/&;g-l]3YSpi8XS\Bn(YtPiiJ]GIa6YPLkoq`jT83:pi`U&RIf"_?5kg4/YQ$,Oqg0YKV]h]H`
VOY1ADRVPHX!,4M9gSZc2Fe*a_ik^*f(T&ja7;1%+is+J8KKh$h'n+6i;Z`(H'9Z8gAN']#H.H6p1/fL76=_s`M7<55UqiuZ-iCoW6G\,TM^UK_->LGW
gXig1i@g*5F)YWg=7=;3ZG98MBG^^*Y;jm(@IT_.^[b9J>E>6"Z,/mC_bubd(^Nu0IW[7ke(T4+@IZ_C+3uu8N8MVYdgBIO@osGcRSU@JTOkpTDmqm]!
:P.H35*VsB>S.1Z3s8]kZdPmrbGU)r=7&jR:F6c;ih0C!5sLEJ7Rggh=m%YcT^HT`3'2S`R94/j"`QO[22%oQ-Ylce-[%7'U9]\l%c&#TWXqa[H!&O7q
nf#$>Qe#\m#SSUh_'%4PWNs7_qoju3\rZ+prdBdmAmBH#\VkOG#*6hNh#'!:K\'(PjW:-L_kq/*r21d</uf+$B^t:gC)sVBX$?pb:U(W)Q>C3kT81b;Z
(R35s:Oc0N%TUBp((KX=BR4if+F8!$Fi/K*VbGUY@/'SYabq8#^*C:?>CHFu@6E8uo)J1tC+-C.j0L)QgArp/7j^/Gb16:%nj`FVJHJC/K\$Z/%9J@s-
oDZ\d#\-_I,oaD+tD8[H<Z,a:o;&sG`T<g,Bu#kis.+=0!K%DFmAArT3&ai3?06VJS]q8bdUNq*hSBoUmH59H#&n7_0C<Bo;.q<8l1$5bVP@JFDu*(^3
ACf-D-\Amg1=\4=NY?&-LZhK]a1h&#f&hu0U*oOJ4^+E13.&"&/3_*40:aYZS2?j4,"^t0oB=%[Q0irXCXh&n_j0c=6XT,d1U<9P*B/Cs$H*f1-f<E8j
DI<-MECtH1ad^6MC72H`U:VUW-(@m3E(]8j$**q\AOFpGIo&5X*aVpcR;+h@LiA'TJtRkY[A-9Ne*hZTFQ^'&l8UB)S$<C@j>9U(d^r0)5%9ogJ`P]=%
'.jaX"(Aa6h=@2<AH=N%J(+2Fo2_/`=01Ii!86@`?[AfL-u'C[HE&&-D5u!V-E["[m>-E_Nq/"@6Zd=O5cX5DTJLnQ?HpZaPLCmF1S,RWAp=);Rc0,l@
N-"Ed8QO4@(X,<KU'b#K=I+3iPQcCJ'*(F$Y@)B@_TKE.B1u:m=$cLu;F$e\KW*Lt4]%iP&-QUtJSg$G*=:(5Ma/Ph*XrTDBf"7TYi=d.L0I`9<tj@<N
J>#Ke^0_l9!C/dI.41/XEkF^@rD/0b>*E2@CrhQ5G"%g?.+Jo$C>1nK_!M$^B9C89_`(qe5rCMh9"+#Hp>So4XAjMQe=llhEa864bbb-i2rDBt,0&[hH
DpH(IH.?`NsAA+Pj*]/+fOb3@a"Zq-CG"qRqfD8(%9;nh^W[l?(8fAJ?8jbN.OK'>?:'sr[W]$mei@df.-F@%2Mpl8:J_`B7>*^h?Z\SKT[OX2I;LQJT
6QTcq-NM0VI!%G=`MoT-6A4JC!E$;N0B1Xc_t>AO,AJ,p*NWN@+h0[kG/66-Iqc]XcTH<dJVFot/Bt20%-9bSBSP)8b"1*r7rF';Epor&n$#TVEu1h7r
8\T#jA?=(%%M+R^ciL;bn,.O:pmJ`CaXK7O@6FkgMD+_?fi0g#Deb`eZqkqCg1kt\l4,bf&]sLG`=.Xl;N&@hb[>gei\OF'!5)D9gd&f`(s_%d0LQ@jD
nBso$UjjQJ6IsRBp5$QbZSpNAmApl1[>q69]gSo)]'BUSCY<Kn^YAr"=iCX!0D#X"8Y?;]Cgo@kNEPpCoh[(8)+hL[ck^qJ*T0ddRR`D7oL`=6nsi4!C
XMXqOXITDl1u)d:q$a/<S'+'uU+HCFQ><l5Et&+]6ja?OG"AT&VqF^Q!>(qp(;aAEjN$KAc4\>T=Cq#(P@C:.)>4$+Hl4f[QbCcA]<hZ^)S?`":p!3YT
?ofu'4f8kRi7-Xep@,P*$OcibT]p,2k>2G>Uh]89^4_'G)<HIecUSLeoOYTr<@9V0DXa=_&OH%5sN/HQ>Y;^D=>GED0!;Y)QZS>(),,_Tb1,*ik\QujB
H%O.&><i&VM_@9kd^AB0]IN/s,-Pb)^.@Uu[YcqbK[bnXc9l]%j\uac:0@sq-Jcq;k8JAN6=;Qj9YjbF^2buJ593@i8'W$P1sGf\Egh$4F?th>Mk%i*j
lS=*a5i-YaeeOE_TH:m=NsoY(cf(F<5@^7U&g\:Y32:.nt2['!hX00nl-D]Js9ZUaGHYb]did.:B[d\>en+Q=2'`7XpjtUVk`Jc36=&f[*hX##"oW('U
4<"hAFQt3\O[CS!3Ig]Sr]D[G.NU)r%.%;[5#GUO%jtlLBU()r@4j1o#sLJk]d`8`92-r5d\rjR:4;QpHaZ+[[5tR,Omk)YTYYlK>R&7V5RK+Ke4T5O>
*!Y4kc-4k'un)q6gQ8f,s3]ujUNcJg7G1jhd4c:enJ@LD$^cW:r;T]/$_Y)!*@oT<W_RkLAd$51i\eRh<GXP=\rdQ>_(>c$%lej"4(VH&amU9'.NB[P:
qrI43krJ#D&NogKae.M(ZJ!Z-b89.)Gkd3oM!-e6T,4":.-JL*5*qg4)9BK1#lUQ-4/hSb8Yb@=9_`bT"EKZ?BHH&7(9b,eF7=9!UIaCB"\,6VQC#,P6
rR^r4qtH.4h(O6Oebol%lM!NXIh#8Qb+78;+$Jn=q:hYt^)1+"M8,gmF!lq\CnKu5+m.=sOnOqGQo!/:&,ee;quK7tNf9&8Mo=aRV9VS[\YPaSkBZ>?5
-U(Ml<(X3:\iuXq*!nJOTsJ)&,f8OH'TE=dd%A#Ym8&X91)RX#oD+pBj1HBe6pqU"[K]pZ:MU@(cXmF1M6>sF<iaQpGOJY>3E0k?n1.)lL/QW@i#X,;1
,(`(K#R_cf\0-p%^B!fX2-YTJlm$2!%]803"^\S6NT+"!Z6X$eLLE$)_%X;U37U)@0&lNdjF/FiO_,n&9["5+]76'C\9DNT4DVDPDgtheB<WE"k+g@W>
Pj!BfQ"@N*2Vn^[GWSFe&52<e+5$g*i-lt<2EEqer<Nfr^;lB#Zu0%sD]<a3s'\s7q"h0*eC=Q30u%Mdf;2i%['VT!9heZN9@1FP1^A(i?q[B^UPca"A
EAl"I`T=d41H1p7JWUbg/IXCYP30ooopql2&VulbTopCg17U+NOc6C/sRP/7K`2X('N"`T!nbd"+%udX>21TkY?N)fh(nZ,%Y6/<`EX?RD\jU<6'[(;F
;mb(q>eN$Eo!>r0nb+Grl*tj^T<@hP\TL>rYJPQN?@4?rQ#m0]T/-$[4]U=1(q[`kQ"a#GprU1fY!/.D+=Dc/fh-q;+SG>g&\edSj9VbNTB+`aU`!g69
F\@";.<m!lE*q-a20PXR2&.,3HR^.TNmK601,=0*/fA,98m0:()Zj8h,;8XjJ0iF73+U%Fi[<5H;)cpZ4,%!lTFi;"\&MXD(GA(("#(+8f2?:+<N$Ni*
Jd/B\4F&4qHq=Bbdm[*'ZZGYnQDqf)6.?+Er,WpTiGNMPQZVRYgq>*T/f:2)(<Q#).f_mR*Q4d*=H(d5NH1#m<?td,Zf\#"hAH7\R;+>Mn@&pa*M0/($
SmZ/FF)AqD=hE'.mqnsB?NHg7F*Bc2;%+Ui?3EI[Q5+Z3o]_m/Z8;T;.'XZC$/PD\?Q)N@UI]b?F7@kK2"g1e/7ca/G*Banb]Zt</rkF_V<;GMEK*Qk/
ON"-ja-[<e\8c-70>OBA)fZ:89hHr$nM2qf>=EG?,>haC-ZP'bUD]5-Z7u>MP>I.A1reFAuVgHic%?mX%9!W%F#jGP&:9>l8s4FVn,dL]ej7DBE4?Em_
dhlpoaGh3MqeZ*_4\@,"V(f5i1mjEW+=N+cAh0@-q<TEW%OK]WS9l9kVlc3?#P7&(OuX2uVd9m1T(@DdQThYYL1Wsp\U<9P^)nZ2%F^H#HD8@!b?)e1]
nJXiG?5KP6ro_^R?@PT&$iGM9"ln+o:R2Dp[>kF:HkiCdVtJ0ZA6L-.80j\o8]'"ZO3Q1mF%F_U)Plc!ZQ>?i)YS`0&^3&DRM''0DGXU;<B,"kDD<(R`
pkTR%uWl9_YA(Zl-bHq$"tViuaXC\gnCiGQt6q;3b5L0LThQ"nj!UKK\mH_p#?c"6sZO"G$/@p,`WOF;jZD.K,C"A`[/JF*.^nD.Kpl'$D3>H^HDiApT
(>]8K+>3'_t>r;5Z\T08+_`HS%?I)NL<,2FAW>#`)JD7SBl8HT`1ja"FNd;F:"dUMo+'XTOEVI)>KZOt`SL;aof]u^=!l(5@JW64s._[_1tP#2\8R@YD
;Wi$]HU]Ln9_<:r8GJFlUW6*tZ4@4j:UUO)*,C4Ie1qN5cho>+eZhp:#L.>iQ+ga`Z3[?3lj&LB8gc1(Uo9rs+j;1fR][1Lrj3V2lSZmWS0r]naU,bGb
RcZAs#Zi10(lRq'X/*Z.E?`h>Kc(7.:BL<4MLQs=lpeOBW@Br7N&md&Kf)8AY.g,fY".c%ng#tV`JIS>8k<Y`,$c0kcDMQ!8hb6lS?OXZoEE6^Nq,''W
bt@_(eJOZ(DULO6>j:M4frCe8Rnkeh0=Wk@uQ5],^X_WW?t7\57.`698Bl4<IK1@p>b2^+(FW@6hro$HR"[Eh',jhWE:5cR\@,ff>_eUk^,-Fd3GYbNc
Mn[NP%D9np@$e=;:2)9,1AZ&V(PJ@C5"03HH[>_OBeNX)r$FD?]`Z>Ar16;-3\Rh`D]M9k3Wt#R0fl)KP\'\HZM-$kA2'e/>j8QlXtp]hNG%Z0HtiS8<
5&#"e"]JN@ZSO=WRohmOPIh!3b-[8d"&Q+/Pji.-kgFjc?7e/d*(?q6Nn4$Yd\R-CBCU>,AN6L4>1S=VPt[?'"@l_nHl07'D+c7suR5';#Bg'6tYR`9[
ANlk\V&dS>VO"H5\,.Y04dVZ\c5mg4*TH9tj$P#iJZ;Zh%cUOH*-$0>U"$nn%+lZGWqdKoq.b>SjpcUT'"N+%(:If7],'+ehnQGHGG"U>kf/um\"M''3
!+#H16l,+E/5T(8O1tPOo?TYuii=a0^[6OHeQ6)uotN1)Ft>j>pn*;5rGHR2\67]!DD'lIo@p<uR,+S2Xod->fP<Rgb?/Tb/Y]j@%=$A4`R3*Ka%f<,F
Fi+>PW@7V01]mH<=ilb`-2f7S/2@U'IO+1&H;fm"6h#j>^.QjkKKog:Sb#67AhoP1o5BJGC`:;JRk.f0kQL[9]8,f$D5#^qgKC8gL<?R?%f*5^oHQ*7=
E9ocElX'm<7U$_S<RTf9CqoP(5kir@NG`ZT;/R]r*GPm1(ZM>AhdCRB/@#C)Tdl[b3?d4`rW)eFW$E/P&F-X^\-NQXf#THC&Wp@%*k"ZYltuqk>R(62F
&ia<J6IPU:oI*T/E&EA^/Gk&[)#8aN:E(*]ac,8hHUiH&Ar6A1ru+2oRNh!MpUVCKc7T!(,/TI&<QB/$a:K`t@C0kg;`CI9u#leK;E=Vs6mBrFck\kY`
_1+-/PN5L998]ArO%>'??aW!B@hMP0?^-KH%BNs3Y\'+Ji"q)BY(gqN93-k3KW.jRF&50nHST?ELE3`hU5^m_1HQ]!!/CnX_5`_.d1eq*UPa[F\,4mI%
\X2mj>j&Q;5;2sJgb[e3kh?='579RZL_<2+;DJ^5QV]nEl\/WXf[gSe%u.=OKqZqMrLMT#]$YC<e`aTl`cppBBU`)'6G2,'L)QSYea<%)T2Upe3pudnO
3#!&qYoQpEsro4#`A`[K#*WN0R$:041g(AapsRuC?W@1I8BTW)-K)1]ej<$;eA8XS:1$oiTd2W8*8dLL$6DMMp!D.^7JBD#?2B-Y53FJCM!C,Kg:;*s2
L//;0=^dSR8^]:sZnKL<loj%E.npEC*E+A(J\F.hio6_j=eiNN+gU?cB4I;&#kcBaeEmA*R<^CC^Xsd\#&]e3S$o1,&G[gb27lnS.aI-kWfXmS8^>FgJ
^$SjRCaWK#H^FM5;lXqAj'*T/p[8$]kbYXQ6M[S^7'SIKnMK8p/JH&q6d.H=k&C9lWBBFHg_=p4_OlQ16%>0$JUN*.o_ai<cE'#:P-KUWmfma_"eAUc[
pYpRGqc--)r=!<aF`eg1Xr?Xs/[uO*#;.&e`Q`*OcCC,_V`^Nt_`hPqg`b_)P"P820'/lj13#"e[FOk8c<?B[)K/5FMgSZn(g$.O\V`%Q/Y.O5A0>;k4
'/gc:<"o<lA/OK6i1H<H\!e3J>D*#r8</f""%h":A`ktg'dJ$>WXTpiA6cT#%[1M=3FA;=3N8anAeVJr^'p!T=(=[*7%F33gUc"hB^3(iT5N3<M*j%8P
Z4sq6B8WIgR@2m8ZV9K[[P,D]NTM1mmMRnl,=AT7HQVsmGg+2YoJ6QDJr1D)L,Ob##S=_%MUVFOC3>/qAmq?T'n/ABoE>oX"e'Z>gCCYEkHM3MH6mQDh
h8%j10Z3j8S>o/h%nh::-g&-,XIhdUQ1?NGP&MPBF.a/D"Gk>N^:a2[Tp>QE[Fie8YF[+!U19\3>E>,>$D<KBS=%GE4_X97cSel,NN0Dt;Z(S*L0sd*u
h0giJ&YcR+Rp*!N:qaX3l`_6P'=\h-j+lY\%=,7>kZim5OAkdTf+eiYSch9H557-U#aHFmfc:*2]MnV<J]5k4PqHaP9^p%!O!dc0=daZMq%lnB>)8#$*
-YZiY+RsDEMP8@"is)@Q,oZttcmL"BP"Q.*]!EG!qZ(\OFW/)H9oqE9Jh`$Cd4W/j0g+A\VZR=XCh`QAY_i&HJ:&F`pn#K&iG5V7e8dbE`Ies$'=3'Ql
]q.eT4+<T@qnC6kfVQV)H&U<.bLnF)nY`+7_WTlt*lju3+n#NBr[;q>[pBH8kjDPOpbh3T;RS),4f)H:OcVEsN:jm'b&rI,C1I?-ip`>X.b__)olag7n
mdK`fcS<>-t[[VBHL(do_Ubc(ba>3bI;WnC*90CrTR7pW0rPp)BEsA\6esC=MCuJA#@[q7/)M&n`ceo*JRDiY\(j`ij1u&LFV[G;,Zq=mNPH3,S$$mW+
*dl)=+')NiS!P-Wmc%>iS#\'PWOP4`%(F@6H%>UVckVHINQ[I93@:*/(b$K4S;U/'BWo.;'Gue1t8@ARh&&jiP^+e+E6ta'mqNOi1>p#,7orW?ii-@4-
PJX6rsTPl\.fV,9NmeWd><L+%UHC;a_K=/rMTG:?Em2(3%RpM!@t%#LbY@.dXkrnl17@JTTkR[m[PE?0q$@gqU5_Nd$:o";lCcdl-,R::<KlL6ac)+;N
)(JkX<ZWSo3F>'eBCII9i19j^flop3V5oiAas1t")-(-uQbQVhYqW<kbL?O?]$N47h@Cl\D,?!LXQm<X]_D",.^p0DZKoYO+KUI9o+O#/D/i?U"$>-CR
DG53.Hrk$j=YB9j68?drO_.SD>K&n53Oq5)&lF(D(kd==q)DC=@7=2dUIO\>,B*0M46p\Ym+Ps>F&_6'3sHsK_IOYR*4Yc+9GT904E;b&*/1>/iBukAn
>JN#Z_RKCc-5C4riB6WLb!.HpFs8=1geAa;!5J\2_.1!/:VJ,GP1rEf6S=aOi2,nmXA.>%e"5FWC1rK?d<Q.!^*-*GcDIa@5B!A47%VSWDL5gChqmAK#
?Mq^Xqeq%c/bthM^eK)Z8%5h9m:!nM4=3fpKb6`JR#Vb%\_b,>3eu:NZu=WX4Qe3)I7]71FOHN4FqdktUnN^K,tkATKNo$V4XD=P+N#\sgE/.,CPMDH,
!1V%II9@l0DB$Gah75I+Pu`_ec*[sGMtbRFknA>01:<#f=#gfZikj2pb]UVU5\2t0o"*pm_/Stf*[8aSXqi#^#\;Y@On]ZhmZZGis#C0qW$8LFqo[A'`
LmbN#Q=7r0YCLd;==SqE:Nt:"WU?oXU=B4P4nr=Qd4(FV8QI/f>7)^.oa1IfVRBQ;V-[DGI30#++a4XVcKaN^H6@P[;iQA^,;64"eQ9<T0+b$SfJ(91/
R<Z<E;;Z*SZFFW&RJGQ$l',g^I+3YE>=PKmWi11H9K`_=*@4Ftr/a16(k(c%g\dN==Ho\I:7WtQ[LC7E?C6q4#-1\Ijq';d;U#cE8!.:_nO%c]TE@LA`
L"g.?%u*-`.cJ5bOMI4:02LT_bOuN@V1?A)P<hA@M=\Lnj0*W87p@".XO24>Ws[pk#'Y2(FcGC1D"_P@u##H/J6r`$q.U".e<VlleD-`(+@ls0]VAfk_
;D69'9+;*1[>o2YErlL3)(Bi&2oahe\rhks76Q;jo8L4YX]hNu.7[FhZZ[46,p(pI@</D@l7#GV]ihVYF-c7K'CKF,GH(,OBq?9:?[Z[1]&71XgGq>Q>
hfs&$UDr1"4iH3+TcT<9CqbVCJSVs&4aafFg=L#[o.`%lZc80Q^SRM-MUPo4`'iG?&US60@:EB0c>+t?QMNE_I8XOZd0mfnH`Y.+b:XY$Y:VDdQcnJ'*
C!uD!'.!R.b%ugY;@2!?N_O>*o`=r26)Isq(d6YUu/paTg]:8S$4)jmK,Zr64nE**AL[NjV23m?u\&skr!5ul8$uHZs!d\-GrMJ:-:s16P>A]N-f#2LZ
aX&Q/*-G7PQo6je>"8gg0PH7,-,(BC@B_Vsh0?'@bRBXagH?6LHi%hDVgF]lYFi3MQfIa`!fQK^)W=lbB\6kT:Ha%*=Ph1&f1)BW<Wl#8GDBjD2X_l:/
f+]SBEF0i-+JbTFTK9(.[(4YDcjthSg]?D[>AotFe!#I%rR]?.e+D3AJs(#fM!On<8!:WK/%7,U8Be^Wj\tVSkrnKD;-VCi\Ql)Y/C@#R>qok0%#e5hO
E3;C51ZMefF^C'*Xu4oa]KI#M`c"-1tp^/\C8Rp53?F=kb5%7uuFk*WuLeg7Ec\ok"q#N@e#f4_5b1;Gg@8bP;SO0+hNF7$Q.7T.ST6^lKQCo^;Z6-!I
gJ1G%-f@[GfV[PQ-P_cek);XGF)%FuK,Ms>m>I'aOePR/+24$'=s(qMVpdhifjU5s+]BSS[o/iEAR7]>Z>Rf1bDOu2-Y[Q$X07JlsFS*oZ"gOARm_Wd3
6L0PkFp38`;,8gjC4ksh6g(BtD7I5pr,ta2irZ:OJVSsb1!:+1I_esKl%*Uf-W$ufShq<+<$1lL1XgtZ)CbSr5271/gJFRaHfoNH;A[s(1fshr#G.:`#
YH;A)kXA'.F=.8<`SI1;:,`jAfprc`>5gC!d;$'qAOL9F*9n6!=IlJg3p`=bI3ET\dg[NJV&a[G/&"gN3VI4ol(ch4*L!KD3`V2<Gc>WuPS6,/c'r=ue
Wdi=al_\'d)<!T7IIZl4s-+(nhi9/4)r6RKcL_a9Ab>kK7R(*JuF!^0m1Yc]Jo;f(3Fge;niA^1<om($&!ln>ePO_h=7O&R#Esir8#Itk.F2n)gQX?WM
:[7[N88M\)%A)"7CjR[2R!=m%F4*oLj849H^9E2qH^eK@=5F!#U&7X$l/cAQSNJ>YV_*ll#;lHrF:WI[igP@ZRedD)Csld@S%EZMJj^)@7ri,SOt[+ht
%:0`(Vnf4<t,<CAV;LpB&\bE,,`lg7<hMHq_Hl*RYJ@l8q\D[h^:D4tI[QPnt)ZsPQG9Z?+PCH'9caPZ.1a74SY*`HV&\W/"q(t)YqZI4X'?`@YF"*?c
Cn<AJ2*!LRqYp<m-gc^;_H,)dIQg_q<qAgf%9]/]Q*nT8L`d2h=dHMaBn$#BmgU5[]6/uk7RVa=9q;$oSKnOSdZB#pj^;J_LEAp`$9]XLtYp:h$BYNEA
5BpCXVoMYmiRo`-$=+IXnP119ZA_B$e]SW2gM;K4BVuu<J"=AT]!r$Ni+ol.UcYu!R^JsI]6r%`F_S$c='0:&Pi6&#jHm.GN/a-?KA?g;k6>he!]S;]^
I@hpS(e"Q79=/8O`-=60F%sK@l?45UGO9Vb\]/&XD6@@`?XsHWC#jLf,k*=@m)5#LW-25N[Uq)H`Us(eghH18G;I:YemEK%0J+2f5#rO)flFm.s;4YMu
@,o=!Gf-.H`HpA?X#=\"r%g,PG:b0oF/W)5Q;aQ#+bPYu;n#:Md]_Dbt/-NM!Xpi.u9YTiWj-;b%_+dU1g6FLCMH9QB,A%81Rl5_%1k9bDk<h>rUAVA%
f326U_pFC$c+qj#/jMKZU8BY[W]Dt-\d,t*1Dip$NoIDVEKrmBo7aY[6W3?X[06N.raY?b8+q&6*,11tTG`m&sA\D:oD&mt1T%Ai';eA6@)^F!';)jTL
+Aj(&sJOA?"cHNMR[uZ*e?0$pcFo)mB!1HYt"9.X;?#\=iLOG.7DB^^@G`6=M]49a"hNeta[Y*YTm55npSZ`Zs`=6?K9++,]l*]oF4dV!`;?-En(:L+.
HbRK>9:W)aV@1[2\-OGp@oE@I5?s4ekKa0Z-,u(O`uH5C3#,J.mLHptJ"l@^!7_G_<H2`V$7--V/#m$BIPmAXkX+crX_Li'P-fke5)1#Y(<^*PL5`%q,
/@eOJBZ3V?Fg+4@=>KqNFIh8HbZl^h=8OT+tT\`L#=Ak6Rnt^Hsm-Ef!2L1i5`+bFUenuHs;,G`*hdNI2)u"7uP%f)Lo,u6,q]a28SlIjAk!Z`NJ+.W3
NT\D.Cl)"Wt):%ALbq8k=*sm=Ihs-_hV:I1Lt28>+AUG,ZJKVaN,s5S/Q5gnDcp/!/@8>cRQ/E3Y4!iuNhV]ITb58e`k-04)R=%q0&27[-^5k]N@%U3n
o-fr6/(T/2sTbKEjO,;blcYRIWhZZ[uHjTCMD;RMI-2f2E=T]ouWMDa8;5.2q_WM2@GM?B+dE5UPr<qU\f-m\G_\W8S2WFXCa2$i/lgO%?.VT^'?!J@N
WEmuf0E^ZZR=29N3dDFq.B'F4mb=nT<:/#PPFa,_s$%oj7K`/s^-5L&<Qru&UY3l:=kWK6I-P.HrW$E=k/mdec[5/aPU`l3J6,)gI.@d&el#).=5m*nR
&^C.r52@1-pE*(.P6WVi3u5A$i[M8fUh!?U98/p<%720dY-PV&\<2PBf!i&6?LA\c>gC]_=N.P2k?js4M<$\O17lUV4`qV]K449-]N@9E0?%4eL6ZZ4e
Nh#kWT.gU\3s=M1_ZNt6Z\Tm0]90HI"s^gTSK^&L/fEtXEJ81*N;B(At>-oq%Rb,*;CNk@IgYf=m3tc+&?5b5=*]heJ-j"!U9h!g]9I?L+WO7K48;8@"
8J@[i4['58_6in"$,"n1X`mTQLe@mGV_Di8t2H==:r(6TTo^[1hRCms_LZgE8,C"?j$sKajsaaA6r*a0ji4qW7l"edbfkl4'#'"0698FODBmcjD6lUtY
7@(hn(D8;1pE%4R<7D4dU/_#^NtFo%BK4'f0M,t7!1<,\tkCZ6;+3<1Q&1J#%ER&&k7g`&j]/3)UhdkKpXf)!rn(K2jt-ZDV9/P9n@\u`/0k=Fc`hU*G
I:=+0(mqLU,\g5o#m-,Uh5!!k<2T^NO'@R%8j_%IOQ&S?(O,?,/)O:Ji)iAOKRpS@-@f-^l_PAekfC;?gZgOnt-@9E[oY_^s9nU\P60<#+CrA;1[rSk"
n03_ECt?7<%d\#Bq+V_&^cVh(H5`,-;nGsa`g`EMJB%[A";@L6\Dd1B6EL=*C@2\?=&A/j[oVPbqMnGUnW/cX7U1:gPO)-,+)p-g1YWf\Q3/14D?Tq\<
&kT_2"7\9N:P3.o:M2gn%apmQ1@_o4Tl/!WclFVA'e)\d;Q#8LtK4m_1QJ$m_NLV*MC^DMsT!C5J6iLSt<]AEd%/S\gKAE,-);Kk1-Mj2*&-@Z$LiU<C
>;UYJEu[7@`1D)OcpU_Q>*(YRD9_!u(q$e#ZZI;AG`R8[ArfAPsaPb!\=up#3.[5P_c*=s<8c2E1+0Ma4_pVWp;dH)=bsK&NQm`>Y=..WrY$GJQi*/uN
h.acXb9j1]j.,H?G9CZV"L6n3".;,nJ[T(V3DaLp6"DBs0+Tp)]#cM$ge_Lq8rXP.]hC0LX0:#S[OQktpL%]n7%N9('(5`5LuiG9H8diJ>&aE!Y0=RFo
J4eF%SjZk](=[fD307_cm\OYtn;+kOj5'O&$lB2n)_SE3PAGk.k*\57_R1D0]-*sB%<Lo+XXh;3;[U1l`W?"pd,]`)8'RF8l2`%[dE;eHiiSP@9FD&Xg
Ii*?r,X3i(D,HQ6'd?pdr,X4r6)t^MZ,=ar\M9FGBqOCiM+(%:U2mP`^IqJm`)b3MMtscQb\DB+(iAbM0G9G;l^*PLG_S54CaOVB\i66<GWQ$h3C%$'4
O7slNd#@G[<[`!)%\-DG!Kg22cTZk]AL>rCpsWoY<jV\eQl`HE&Ko=]M`Sk\N-Yu/ZAc/Rp"q9G.oD(k?qZJ>_&jS"`LE2kLd<c2m]AJ!-d:ikPFOF'.
O[[^""I:nfI1KJh.`HD+/T]fd9f0HQumJ34'd^XQVp1V!(&iPZfupldk;Q/P1.cYP<oAJ(5cb"7Kk[7Z9$7L#1<-$O^33p\(R1O`;bNG-@^MHISC?;@h
7lDp$1HL.Kp'Mj;n!'OgKmakOC.#r5q7^Vp";epa]RkbX1g/8G.03T6=HKNsu?SC-<7i!F.-4)WH*`;*.WQ<oC9^U<r!Ot9+ob3]8&Q[/A)G]UkFi.S&
ggd9fJR*!bQEeNl%G:1I(5e%o8bO;o^Mbd9WpQiIPB[4;uf(4UY_XA]f_alO6bnQQsZYH:s"T/7**5p!XHZk3CS!q*KOf27rg4/)!\SF5Sp?%.l]5Fhs
l'77YlulC2KP?_BJ;f/8g56)PG"_Rd4E(>o%cX\IWoVsV,h]fL=@"-+1l;aJ\YSeDi(DU,#HZ!]'(9)uQF0ZZCgCLaJ=%9Rr8EZ+[qO5U.5EE8U3<9.2
c4]%SRFTt03kj30)@?rmNF1D6D?&\k4d6*#+B,If$'INrT'`1+gV;GeIGja[[%W$$<E/OI2i9-n+?>\_X[&&1.K9#@rETc&N,IU`Dr;,4Nf)Rj-u+Wla
%96UA@BWn<%d9m(%UfJk!<r;P%6`J=a7KpOAK,_lmY%!3e$Po;%)IdcDC&$aYJ8Gp2YO+u@_smcR1Zc)l79K4N;Bs,L5.=4hg(gI-!M,W9&]#7oD2ZU3
FV_iSmi",&]4n!skTEYUOSX;W;B+kK]0ap.##^CsrA"69Dp*,XMQ6'.5V^WTCA2($>.hCX_";/gsCJ+</2dG+N2EdF%]*Oe]Q*l0\!Kp2G5:OAU1k**/
J@W[@b>qn2@'G#jHe4<?WA.=p-"/!"P`X(IjR*&meCt'$.[dS0SSUNC6.+tda7Q"".N@r-mbIX;-5l!("leIuQ<^kuHc>QZ>O=K\)=i/?EpFfC)nm./*
9;;X,'e@`Yg(/CCK$`1B21_<07K03X``4pNHspWW&R2=P`%fKD[jT3X2J$Yf,!2Iad`u093!.[/q?V7PjQO?9HeT*d[=1^kKq%Ace-64RR_!`&rAMDCe
L:dYB/_bZO&Au$H65NQOXtWR7nH(hq@GsE@$]WVA$0jcBP,>X=f<;&QHS*\j*RtYK"1sp^AjVta?F&mm^t7iHO3][VL*G%0'5]9eAUSOqWh8AMT1s\^m
.C\(1ds[_in@7AkTg<3U<iMr+rbr?Jfk<iGnLiL[`Q7q)2Tm/C\W>S1'L+:OlW=@Nr+JWDtC5(R$^hUElkZC3uaBg9-RJG(VP*.g^kl0mrIIbd`.C?"[
ZXU>aI>1S-[4N$gV@I"=nAWbp<JVP52oK1NYe1i_tedq0QedYr![`/:JJ3*cu=Ob4jB'F[mH,ke&!>KTbC[8=gMEjIuo#.Y@R\YGE9(#&&s'io:k*"9i
gL]%uPWg@/*;<pPsdBXKu7-Y)gM$l1S,ReNs<%D`iG*'f%gNKXSW(-rVr!_CdIRDbCOXjYPKSj/K04:dnnT,iB&[%]Vr:b*42Cc`"ldP4tj(C$oJDtI>
\bEO+hCRCJ?CUr1OE&lQZ"Q4ejS9M?q4TU"LVQe-6KOU73TinHKi*7sK6+&^Q;o?l&_cF"&koTZR^Dr^^[%Du,H$tCgP(\X&#+K_I*Z+nAU1a4*//jSC
%lt&/:,6'\&ds@$jBT,T@$27`IF%GU4'o;'BfudcG>T!WlY?jqYp.\mSj/W54saK+u;\bn3<X/ei(`[qks-6_"BpdqNUNVM?nq+.FG1GNu+faJr*3r!n
SNEZ!>!rgJOWPZp:[;!j&V.4APIZGaifX>R^j\<C&4)F%nZZ2e%B2]@Z:qHX-ci3-<?T2*L<2m^Cl9H4!07g=r[4s%<WD'_a=i&-7=t03TRG$OJCQELZ
.eRa(1RP9`u+cL"Uo>@Won`/THQajGY![_aYO'.f!QLcEu^+q/"nK/hfRQFfr8Ri83n*5m`i/ig@jS822Z<:mY-@`i-&T;54qd?F$j-h?QaMIgJL:Mg0
3XV4O=\YNSZUnP4O`o.c*<5)RQ&N41<kNET##G]e"@E(<aPrep6lG`@-Ir[Y<9Xh't:pYsPT_cNE3>\HS+aIoaKEglhNnuU51[!@-0/AB*82J"*?k8=:
.Va0!5s*lhgE$>`n\?[()p%:Q*"U#OeS#B,R(-/'ii:6)Ap($1l*nte;DuML&Zq@.)Fh!mV2q%&Tp49R?6,ZOIeEW\Ml4VKZcCrC5<DSXqF@/*``<MM"
Hl#PDD;U9`35?>RO6gYGV46cCY,-ak$"H&h23t5K.WH=!fBf:E'q(Fe7<`Aj#CdjMcTR<V:LDbjd+$OL;Jq!b0ZhJ&NSsW7gFr1>]P!1qoI$UlQ=]@Zt
b*C4]JON[*39Xh_h@%HIee70V[i,,_C1&$qD%s@%18*bOM6YbmeBR'5gX6A/7AQN7`_oca+SQ)Z%k;I.MmJ9Jf?r8CrCh^bhY;+)hX3M5Z<NM.WCo^Yp
mA9jhd;i9?MLf,LrF@5(TE&M$2a.ZD`JjP_-Q7t^&l0Du_(okf4RWRP?IOhE4%CV88rC)>==_'.\3CZW9=-;:Xm8@h<tg[\ajAs<Q$1f)k2CV>rJMYfY
c'#B"^)US#o6MB!h?_$1EI,n1e`Sme6]FXpZcr,eC^")/eR@4U*,sUU/LWXB(ShV^fXg[G"CNF20P&2gMN;?ie>[8nlie<baN7a"8&jo+A0W:.Sfq+Us
dTD*X;;ipUQU\S)4eY1p=#d5B3i&GJ0lFB/a3<'S*cd[+G:cJr+t*#Y;8SP]\4Yt<jQsH+h5S5.H=n3$%4GJo)ZMi?.gfIW$<\>eSXG"9D#-`p8%WQ&5
fK1B3uN*E!.s4O>+u&$9^;$L)$%%7:u;tP^0WfFj1Wlg$tgs9PG^ssQ#\+MZ;n",5Bhk9MlQc=\.^Ns]UpCU-baUXF*Od3ABcoHd(k]=\\k+.c!<48+[
o&Ml@M4:+%4.Sj'.jN^Q!(-GdL40b2f!K[GABo/Lu[=Xd7@&8eets&?Ao7dGLZFbmC,%T,":aRV-iH/?5%5.]V_TWUAHqI5*`$qU2Br%`*nV/4N27d@4
g2M(#M<dm[&Ho-OS2hZOE!bJZr\#]ZWq9(b(1's>9K[]Fe2dWP`?@0af8:P<!he..G,<;1Q[J;D2TX`d4PYA&Q]_KiZGf$Ph@<Gk$G+1P/N@A-<g/PRC
$/iG[!oB!i;e"JX1$2qLB.tK%S#/cifh)"D*r%"2uW.<E;XPn/UX,DoTb'9SQF#T,3@e9<9W*$iNpba%Nlr[Rga^'[]`j<q8mZOIPn[SK0M:EM9,*B"q
@klZrF?TH*`Wpc]Q<TnP#\\6#/8P[86,KQ&/-@3%f#s!+K^/V]6n1HmCNEB;E`>#3,,&<-cT9StW`).Ce^3$`:"gtqH1&W$?(ab19Rf5:id=bMQPX@1i
"U5c;<=01OIDlX)S^c:)u2[iYJ/PgBLdZf5j*Zc>.''8[N#9H2IkAG;G@L-1b;AKH0PH4AfBG8@T\O=PG;+5S5:&YEFKddi5ffh5)seTP2bQ_$.:dU?;
/_??q7C1=1CmFd^L>?:DdX(B"?2YED\eaJE=tnWDq*enl@<H,laL`aVpgr2S>`<c#M,2jn/>iMs!l3"Xp_QEf>1ojDHU;8T4+*l<"[V=H!VCK[@1Uq4^
4')mZ$uF#!oZlWq5baeaX>\Harme3iEi_s+"a8j.meRst(-T9-+`g0V2G*-BIB&(LuO?q&L,k\,pA@^@dl-.qu^o:2ta!6VpcH\hFXqrU^L_-D"d6HbU
:po[>C0T(*2^p^DVK;Es&TK$oG<m)/>Xg44IQKP$YSf[lb!6Sa/p[jYf8^W2JBjVWS]?SEUL,=C#3!Dp1aFFN5E_k.p?)!M?I>sG54g,s`maugtIW6U.
)lT/ZTZ6l(Sb#,UrLUG/^2?Rl/miKL0&+6.[gsi?=:./+[g-pM&Zn(#.4e&9ER/lN)D@Mh)4Z-SprDFepQ(r[5.7"kY#mbb!o,LH@OG_t)*[nm-F6m]c
\9dDo(K<4MI,A43#Z`Fj#N\cf(mke*La>$#1JNWML:f?<K):1X-7Y7@!OrCS#5\I,h68`_SV#o6c*n**tI#foC:flT3_eZ^S)Q"^aq0,\U'Il"4/cF',
#ap=)/JNS2)[BdocZ"%tSC1OE6bS,Q-jpU9;WW8=_A?D)Y[0C=$eum/-"&MSdDh-?fRJT_&6*=1J>WcrV</-VM7(1n@r\VD2O<&!H:eI>fj^1Hf!gE5e
6q)CjQ;g3Bm%1h2C6if'hea2RTcFVB`r[@^nTb6ttnHb7lb[*NJHqpr)fJb4)<=u"=M`"%8Q6BZ'9@<W+3gGUMWHplGJcYj\`b]*Ra3"'7ujKe0J:e%e
CqR"tDM4hoF4hH7@m"!.D<LLaREN&b*]3Oo=_t/KZ_^ps)[,ai;r(*;d;6ZsB3*U_k8ELc64bSNE]HIMgegUX:Qq<pm:fgr<a;^6+*%Pe]cf"8KG/+GN
+$6n]-:&^$ftjTM[-]%egGb:=g]"\Uc'&r.rWnJIe&Q+A[n%*]kPD[&/m$Zjm^<8DR!;)7R=;C-dL#R0T9Am2B[4ALPg.bSPm%ADB&OdL<RfsY@a;'(9
o%a6Q=R#&$g'FHE*)`CerW=<#pl7&cp+,^J_*IPh4S]:AnO@WZ.d)M4K*n,,t2Sg:RQTn:H>13,EY*=fg.>Um;a[!i'7W#+/%Arr%G9V9(oT^g&_QU9g
NZ+Ji%G*!3qXC_:cY5rdZn>)hZ%Bq8PU6*"LHH+k@uXYYfqkST3XMgd=a]UKg"C_\8OlpKgsjCGm]BWCt%nGg'DoJt,W>VFfO]*Th;C@kEV4AQ92%ARC
qm[ZQ4$ZZAd]1.c!P7PV!3%V,asKO.mA$^LH$%4Ok*#t=T1^Ci17B[WHK%s8'@45)O&Vd?*us6EhgMOlIIM0?&$E3[VLh.DfY(oY8PVYC>r@RmoB8P`A
3YO%MY3'M5\&eJ'^X'0_om!Hb"7kH+VebO6uSt;m(6NqVh/5E;'K>j2VB0An3<8gfjodWQ=U7!Mk:ZV<bg&2jpnEma;E_E=Si^?g:gn=L/EX4]7B/I)L
5\.&dQBK]C\saDA!m5u"K'hbJdQceVnBcKpgo`Af'F-FgX8T%HWZ#.AL+BiP%r\VjS'14F0BUtZFBacgp&TLS$R.6[r)NQ1ZJLsO3MBEdUZ>2p@035K&
t,3S'j!K7gdpbO3+15A=Fi=Jbgc=p9k:3^RY,p'!^/En9,no3"4hZ'FF1Q;ba`:oWm>]uC_CT6^kL(U$HIh1f.PCHdI=KiDtV#iPK2!V4HB]9c#r<,BW
U(1S'ZAkJf5+q!\d>Ccl6N(!NQuNK]h#/_O3sMs6bhY2^i`T@+fWH[$,;u7WD3=4?+R$Fn"uM.CG^c%j\E;6uUWd)G-MMmVq)Te*(3gq%!3M<a$iudi4
AM;9G(JWi2qYm,<NYFPcAHJe+qh:O0QjcS&S5OXu?M<7#J7OF4DH38eiBnkV689h4`8rkn9!<JRcI]=HeI#2^XY9>3'L:#jQHs8"%i?c"XBQco!XOe?^
R',7%;46Pg!9jC4tU/cFrTRE2J<(A-G=B4u!gMr0FEHa;NPup<ao?iO.iE[l9`D[X3)Y\6Y8l+]76K7i!XC;MuKhbA<+s)a`gWf*SG<t#K(U9pG3>#X4
39#:H@uTnY<jD#*?Bj3pMB\k/=;`VmfiDWZ3e$TNDb@;q7>Y)K"`tMR'_i#FB/u*0E=&%ek+H[1dD;8,iU"SMN,1/aM-`AA/ft;thu=TSg1Wg![N+msV
]NMRfluM8c`*75%hMP*)t:HU9A"sV'<6?VLa&i@;/Yu9(*HHRgOK$KJqke^Rg/o[^])!!Zh<PmgTEAgI!%>"Mt+[X*io8B<;LII=#PL#KWmgF!)?35F-
Q//nKhmCoCHd6XFaQU_g[r6"5.!49'8s>!OL&VHEcXXO8=J[Pui#ZU",g-];e%'W&s(W^r0^soHM>5Sl8-[p>DE#8iFSCgcI[CVAdn5QI*u%Wo(A?5iU
8o'0JC_"`uR0X$f32%,U-u_5K`tZ9)jdP$%tC;i&F#`jt&+Pg*gC7JNRf,e/p*):2X3SV<%89GK0^LJ._KB/N:23J#V'5cfUVPXjh14)gb'P!F-N%G4&
agG=!)Yf2gbHMP8e#pA''8AJ1skV97ma>p8eW-HtQn@[8R%.@*29iThaq7n[]q%hR[M5``E1GJSflmL0L@XEfEN:#)iaC)Y/$eUo1_Q89u#_VWkRh,Jh
2fFGghVm(]qnr-d"8Mb3L];XQOqLF8;MVjRIGHt%(9IOpbgL%q!iufq1<KaF5gU;9`TQI#dle"8i)V,,A`V6.Y/kb3F;=WtPqF3C'##&=%4g(:9=B&NY
uNkO41HA1ih>7&NDBo9[40)8bA#0iRAq\J(@eEG-b6FA`^?Jg.O29WMbfC=a+djEoji<nG+:be<rP;U8#JF*p87H\&Z$i`r58NL)#sK9%*9M3YRp74gc
T5(Yl2nYKe`fO\Z\Q?EXN+N7?8U^]J!a2CiA*jEL:EB$-r'YT";_665n'`rlDN0KITJ`jZS#NVnSGLAsr1t5Y<N=7FsF(Ers/%,cR([=GJRgD>9[29dB
[PhU3+hN)Eqb_d#i_oWi^\VFBmVm<8T=<@jNp91A=DF^o&Y:!9tfNuq%/0&V"X&9;bC^Gi[LhT(uOM3QJAfE']"Yuc9_Tn9>'+tQp=da7n;WD?'S1JAV
o1(*)O3.nfh#o"'";'Z)1lo<?_+N#4@"$-(+do%23S=#`17.9`EVfK&ADd82/_E-5`@L*NM$O+,WA&kZQ-\n=:L(5)GCTs\D3j5pP2T*LY"bS:9X(fj=
i+8%93U.f)QKpA@s3qM_QcjOA=!0Tb\bkWqEu5<b!%tblbdh]tR$CKt87q0U*JpmsZ=K(#C.*HUA/<:nSa;Aa^JFRFcA0<O:u+#"fPAG>e<Z)**7@/r<
,pB39E].kB6mZ3a2tW1)CsbdL]eIogr[$rMW4MAF8\'k%MIfHU/=>XY?C>pUl+P;)Smk!ng]ZoLT*L8f("n246!K7\ipUC6uXYio@#=fl)4se^RNMIp2
!pVAk^]J'o+F;K%&A2D<U*;rV-u#NsmNp+<BbcH?nW&o!>!.kQ@M)g]Vej_N/\u:J8Oj\0;=nT?bJYkL4GJ6ZVs1fH1u\cOKii1T[kc-olf-0Zd`c,^f
LbFc&X^Qm$@I-lR?+lS(3X)WBY&(Q,KS0(<,'KU8AX::`$8<E'f)q@4A&+UY-AJheD":c-0@h6dt/1fT,gX&TaA.,Ug>)NOnBGGJ36)[r.TEnh"2=^hu
65o^r^ddD8\;jX!Wl9kU8%21.E[p)nZ%V?[Z'l>dEb5]O_aZT@0bg3@A!&7^gr.&o,3,t+Z7j8K>ALDW<!0Q&/%m2AjRp2\5LcGpZ::g27L55!Y./Z,S
o;9/,3d=CUI=MW_Dh!?Lp\uNH#$7`CR>YK'S;:dr@S0.-WASj&N*'&@@:#>md:f2i$fPW(I8bPXD^%nDHq?5opt@/CG57lFn'm8N>NP,rDo?W[V24f#J
7');lD=lP^<4V15)rltA/kqX`Tsf;(sR6Q*(Qhn3Nf@u])iO+<'!Nk=.S$>363H2)60BBZbIDoJ:-<KkkTrIlQ9"Zm/"eihj+_^]I\;pQf5416KA:QBq
NX:OYe1s@OD3]RL5>R&q0'C!<],9R@;5g/#&PP08eF?[k7Tr7Gq2[G<(8b!=oO"<dTi#=Di*r[k#-J/7KGYs7V3q6*+W<3:5#k<:b<T[O)@$jeO;V3$?
!)3NPT1rQ9m$D&TWR=>P'/+9%$SDr/C33ZM"e%[K:EQdL.hA;Q:V5(oH$%OsB(L1SUOAc^AE#2U'0"\3L0dKjpaP!BS8=@mM7>qO]:.I#^ibpJ>Xfm7N
`RolkH<b1*Zd^O,!S8@=r:Hs$K:0p'YmLL\k:]Dub\sPVh^5%2i\B"X/a=W$KVNQ#4E:\*+d4dR!2-hD?=W1Ub?iV<n>6l_.@`o`;]9$(J$r@.\b!\9k
ShLTQ;[IS4f`SggCbS.SUF3%dDNI>KJ0#d)e>uF:nNdXHchn'0UXn,Vabsf8Isc\``4tWch6`-&X#p0j(E([a'%\?JlBOInH%$0%*.;.siesC6Tm3Esi
C<%*%mV97k4,M=RqFCGr,A)/J,e:'p@l?#mskAls7,iurL\T>gOK%rhu9gos6[T#rGV^[d)mE%4ukX>bW)TXX7=ql""1`:FNVWi2`XPnpHSUNTN;6kHs
T_?-.c]W]W*NA51RS[PhL-]@d$e;&]M_R6Q=]rb%rU`SdHDs%:4Ud9AtsLL`@]lfNS]2_'"M%3@ulQhMf[!,S`os6"K?:Uge5.k(0uhE@uFFS3,40V,H
M5]lFH<K0&A>oH,.2D-^V'mq4L%\rJ:oPg5=6'@qIZ+uAn^Bkm;Ad37c<]mHR/R24l2PqH5hiDIpijE^6jY>IVNLDW(j#2I+2q#cKXZl0\eOAC4RN'rD
qXG&NN_1Yk_m.g,8)51$Ef?,d(kGoEF:/g&,&i2!?Ra7"gW8kO#(q9L25]l#DlbF]sW.9Pq$"B:l_B:+RWU\8ug:I#:7jC<iGdiFF,FN?<PbkI,d/M.e
?spe\VEdfL/?hr=Jg)'m*S:"K)P4/>YC,d1bmd=73p@7aO6/uZ=KlV)HHo(fDQf7U*ge7Qp=BM%EVkVC=s)GJaM`>#[[gEr.D2g4$N;4Ie>Y2Z?>aC8j
8@@_j8>`sn=nF`4^QKWY2Xh>btBJC<XC24XFJ*>W!4'$n7)Z)kIi9e.TIUZacj;Io%l%OE:BVJ?EIrd#EUd?K!sH4$^@m>0W>U=9dFu,4,-BA)`s^0#u
*Zp><fM)53$^>n@4(r'l:G%(Wc>\"Q,,[?C':?R*K8j=j8=4e^VGt&Sa48_'/3-\E0Da''$9FkI3'\11[7t#Xfq@)S_-X5cOUah_J)_PchaZ,VqMqS),
GMk4,m._tDk-%-Y>mo3\BtJl,WM<5XJ$-49mdRKW'7N)ZGSNN7Fi6-"hgK:d%5RpOP1cY`h>p^6o3hL,dT#@u^*dVtp/])B!a!;tF=ape%.ck=k0pR5;
"ORZ!/PJPmY,LGg5?bacURtfKRGE?f)p^+O]m=![u`;,_R9#keF,P=19*n"21M]ipGXeuV-)D`DF`=Je)gA]^FOc1l_C^E+5!:UaeP%Q8^GPLg/9@"XR
rpH536&`RZZn3S;r)$rL;VnW4(rqVBKA;2a8<c[]9*5d%`r$1:?C8S;B6j:0%t-i*F=7+X1Y!Y]?jW?'7$s,2VbF*[G+0TB>J,C"-p'+.!Z;ol6d%P$A
ntH>#!Q%.V6tWJRR=8E^8rV&'%D(l4Y3)sgID!d1]U-:YGqPAB^=a&3NpCld]_`E?4aQUq_J(E?Ornnnp-LDZn%[i$a^7jUnUAP^du]qa;XE\p@)TTT5
9'(U@b\ED$O[q3rMQ_s%B6ImD.t]ic/OJ`Vssinhl1/a%AZO@LoU4+]X?(:3bu$9iK1S"#ShF;u(s%:O4YF>]Hn"*D0<6Y<"]"]k0RG1"FCD4P!Msn'@
<C\(d0lr3P4!YdE,bBO;-L6V:j.2C`d,MEGL\2V^Q6R]IXK[YYqS\UdD/jQTE]PgCWMkO-00hsI5V\QYIBLM9$!N-G;QP_JMIDO@H`_#(EQd?"2.;.7F
!UHQr$d&cJ,DW%i&(?[O1g4mZAUC]WPUU:D@IEp2O-CrGS_n&BOP\Gtl&)<JF!R1iaOL(1Njq/uaD2"ooL<_iWcfD$'-Pe\S:H1@,WacU^n3&_:<2&tH
"qF@J+I@t5q?><0h/N2o+GsF>FL\q.[:/_g<klS0-L[o3hU1MV`d2]q,nOBG?#NQg<F'U^PGmE962,&inXm?WS"_DM+Zi]m7/Ep4JeIcH(D9pE:u>Rop
INAa_EY]jU_coQRWdUb(OkgC?UlMS&&YT7iS1DkbprbZoaa99GP:V&c[QiBMj)Q?dFZ;-Dr:kd+&m+4L^^_M@[#'Wk:g]99b8S`3-ZAfrA_:oP+t"H#a
3Nn?kXfXa2'5r^&ZRt,[\R-?\@F?34KH]hqb<d0QrAB&2p5BZPY3:L$rTo%AIZ\U[h#u!':^m3Y$VJ"J>a6=/JW#LGS#hO2a=OV2P]Mi#g\[D7g/0Lul
oiG`j4OA]AJ.'dmH3K\lsh\q'XXI'R0n.$0Ot"0jL$@dBd3DWfi6DVP`uh(RL>(#K.M9)+"aD\h4^0u+%FkZDWm>"3/H)-sO7E2H/"n+V/u@aAcehYm>
DZ-6c>cXC.E9hDlOY!!I')o_LNXT`I\f20;D(5qTZ^%^tWaM[%`n,V2eVc0%neHEeDC.u<!X)$16eV2,Jo^05sO-(Y9ng`4[)3*umPfYl6$bko)&hOK7
_DQ5EC!#DHDFgXGdk4g3ei5Yk;+MP2r$Lpa#>GXh>+jke%68<WFq-bK\%Z*DgUVS1d7M:9eR4O5#4ue(7PB<5]q5El'L@,2"@'cLB1_S5r-Y(=BCPL]'
"imi09b<2I_JF+5Jth9P2K,)E,4QcfXF@"<R%g7\nQ5T!hPh<o71lk(*-0nLe^P"CN<pii"cgQ^i&#c\CD!(UY>n:Q)`XM@MEglLuBnRI08X%no/l]4B
NXT&!]Z]mq\T!A+?GXBX'(fXM\_\g!)[d8FY\2(Q_dcVEpMFaP&19N)(:6.2;a\:o.DL'''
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