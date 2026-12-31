.field64 COFF
00000000	.coff64 8664 0004 00000000 00003258 000000c5 0000 0004
00000014	.coffsec 00000001 60500020 00001790 000000b4 00002434 015e =.text
0000003c	.coffsec 00000002 c0500040 00000000 00000000 00000000 0000 =.data
00000064	.coffsec 00000003 c0500080 00b03190 00000000 00000000 0000 =.bss
0000008c	.coffsec 00000004 40500040 00000bf0 00001844 000031e0 000c =.rdata
000000b4	.code 00000001	# .text
000000b4	sub	rsp, 56
000000b8	mov	qword ptr [rsp + 32], rdx
000000bd	mov	dword ptr [rsp + 40], r8d
000000c2	mov	r8, rcx
000000c5	mov	r9d, 4294967295
000000cb	mov	ecx, 65001
000000d0	mov	edx, 8
000000d5	call	0	# fixup 000000d6 REL32 MultiByteToWideChar
000000da	add	rsp, 56
000000de	ret
000000df	sub	rsp, 40
000000e3	mov	ecx, 32771
000000e8	call	0	# fixup 000000e9 REL32 SetErrorMode
000000ed	xor	ecx, ecx
000000ef	lea	rdx, [rip + 4194324]	# fixup 000000f2 REL32 .bss
000000f6	mov	r8d, 260
000000fc	call	0	# fixup 000000fd REL32 GetModuleFileNameW
00000101	cmp	eax, 260
00000106	jae	111
00000108	lea	rdx, [rip + 4194324]	# fixup 0000010b REL32 .bss
0000010f	test	eax, eax
00000111	je	100
00000113	dec	eax
00000115	cmp	word ptr [rdx + 2*rax], 92
0000011a	jne	-13
0000011c	mov	word ptr [rdx + 2*rax + 2], 0
00000123	mov	rcx, rdx
00000126	call	0	# fixup 00000127 REL32 SetCurrentDirectoryW
0000012b	test	eax, eax
0000012d	je	72
0000012f	lea	rcx, [rip + 32]	# fixup 00000132 REL32 .rdata
00000136	xor	edx, edx
00000138	call	0	# fixup 00000139 REL32 SetEnvironmentVariableW
0000013d	lea	rcx, [rip + 90]	# fixup 00000140 REL32 .rdata
00000144	xor	edx, edx
00000146	call	0	# fixup 00000147 REL32 SetEnvironmentVariableW
0000014b	lea	rcx, [rip + 120]	# fixup 0000014e REL32 .rdata
00000152	xor	edx, edx
00000154	call	0	# fixup 00000155 REL32 SetEnvironmentVariableW
00000159	lea	rcx, [rip + 52]	# fixup 0000015c REL32 .rdata
00000160	lea	rdx, [rip + 72]	# fixup 00000163 REL32 .rdata
00000167	call	0	# fixup 00000168 REL32 SetEnvironmentVariableW
0000016c	test	eax, eax
0000016e	je	7
00000170	mov	eax, 1
00000175	jmp	11
00000177	mov	word ptr [rip + 4194322], 0	# fixup 0000017a REL32 .bss
00000180	xor	eax, eax
00000182	add	rsp, 40
00000186	ret
00000187	push	rbx
00000188	push	rsi
00000189	push	rdi
0000018a	sub	rsp, 80
0000018e	mov	rbx, rdx
00000191	mov	dword ptr [rip + 4194308], 0	# fixup 00000193 REL32 .bss
0000019b	mov	dword ptr [rip + 4194312], 0	# fixup 0000019d REL32 .bss
000001a5	mov	dword ptr [rip + 4194316], 4294967295	# fixup 000001a7 REL32 .bss
000001af	mov	byte ptr [rip - 1], 0	# fixup 000001b1 REL32 .bss
000001b6	lea	rdx, [rip + 4195364]	# fixup 000001b9 REL32 .bss
000001bd	mov	r8d, 1024
000001c3	call	-276
000001c8	test	eax, eax
000001ca	{disp32} je	852
000001d0	lea	rsi, [rip + 4195364]	# fixup 000001d3 REL32 .bss
000001d7	mov	rdi, rsi
000001da	movzx	eax, word ptr [rdi]
000001dd	test	eax, eax
000001df	je	11
000001e1	cmp	eax, 32
000001e4	je	6
000001e6	add	rdi, 2
000001ea	jmp	-18
000001ec	mov	word ptr [rsp + 64], ax
000001f1	mov	word ptr [rdi], 0
000001f6	mov	rcx, rsi
000001f9	mov	edx, 260
000001fe	lea	r8, [rip + 4194844]	# fixup 00000201 REL32 .bss
00000205	xor	r9d, r9d
00000208	call	0	# fixup 00000209 REL32 GetFullPathNameW
0000020d	mov	dx, word ptr [rsp + 64]
00000212	mov	word ptr [rdi], dx
00000215	test	eax, eax
00000217	{disp32} je	775
0000021d	cmp	eax, 260
00000222	{disp32} jae	757
00000228	lea	rcx, [rip + 4197420]	# fixup 0000022b REL32 .bss
0000022f	lea	rdx, [rip + 4197428]	# fixup 00000232 REL32 .bss
00000236	lea	r8, [rip]	# fixup 00000239 REL32 .rdata
0000023d	xor	r9d, r9d
00000240	call	0	# fixup 00000241 REL32 CreatePipe
00000245	test	eax, eax
00000247	{disp32} je	727
0000024d	mov	rcx, qword ptr [rip + 4197420]	# fixup 00000250 REL32 .bss
00000254	mov	edx, 1
00000259	xor	r8d, r8d
0000025c	call	0	# fixup 0000025d REL32 SetHandleInformation
00000261	test	eax, eax
00000263	{disp32} je	638
00000269	mov	rax, rbx
0000026c	test	rax, rax
0000026f	jne	67
00000271	lea	rcx, [rip + 24]	# fixup 00000274 REL32 .rdata
00000278	mov	edx, 2147483648
0000027d	mov	r8d, 3
00000283	lea	r9, [rip]	# fixup 00000286 REL32 .rdata
0000028a	mov	qword ptr [rsp + 32], 3
00000293	mov	qword ptr [rsp + 40], 128
0000029c	mov	qword ptr [rsp + 48], 0
000002a5	call	0	# fixup 000002a6 REL32 CreateFileW
000002aa	cmp	rax, -1
000002ae	{disp32} je	563
000002b4	mov	qword ptr [rip + 4197412], rax	# fixup 000002b7 REL32 .bss
000002bb	mov	dword ptr [rip + 4197432], 104	# fixup 000002bd REL32 .bss
000002c5	mov	dword ptr [rip + 4197492], 256	# fixup 000002c7 REL32 .bss
000002cf	mov	qword ptr [rip + 4197516], rax	# fixup 000002d2 REL32 .bss
000002d6	mov	rax, qword ptr [rip + 4197428]	# fixup 000002d9 REL32 .bss
000002dd	mov	qword ptr [rip + 4197524], rax	# fixup 000002e0 REL32 .bss
000002e4	mov	qword ptr [rip + 4197532], rax	# fixup 000002e7 REL32 .bss
000002eb	lea	rcx, [rip + 4194844]	# fixup 000002ee REL32 .bss
000002f2	lea	rdx, [rip + 4195364]	# fixup 000002f5 REL32 .bss
000002f9	xor	r8d, r8d
000002fc	xor	r9d, r9d
000002ff	mov	qword ptr [rsp + 32], 1
00000308	mov	qword ptr [rsp + 40], 134217728
00000311	mov	qword ptr [rsp + 48], 0
0000031a	mov	qword ptr [rsp + 56], 0
00000323	lea	rax, [rip + 4197436]	# fixup 00000326 REL32 .bss
0000032a	mov	qword ptr [rsp + 64], rax
0000032f	lea	rax, [rip + 4197540]	# fixup 00000332 REL32 .bss
00000336	mov	qword ptr [rsp + 72], rax
0000033b	call	0	# fixup 0000033c REL32 CreateProcessW
00000340	mov	esi, eax
00000342	test	eax, eax
00000344	jne	11
00000346	call	0	# fixup 00000347 REL32 GetLastError
0000034b	mov	dword ptr [rip + 4194316], eax	# fixup 0000034d REL32 .bss
00000351	test	rbx, rbx
00000354	jne	12
00000356	mov	rcx, qword ptr [rip + 4197412]	# fixup 00000359 REL32 .bss
0000035d	call	0	# fixup 0000035e REL32 CloseHandle
00000362	mov	rcx, qword ptr [rip + 4197428]	# fixup 00000365 REL32 .bss
00000369	call	0	# fixup 0000036a REL32 CloseHandle
0000036e	test	esi, esi
00000370	{disp32} je	392
00000376	mov	rcx, qword ptr [rip + 4197548]	# fixup 00000379 REL32 .bss
0000037d	call	0	# fixup 0000037e REL32 CloseHandle
00000382	call	0	# fixup 00000383 REL32 GetTickCount
00000387	mov	dword ptr [rip + 4197568], eax	# fixup 00000389 REL32 .bss
0000038d	xor	ebx, ebx
0000038f	test	ebx, ebx
00000391	jne	53
00000393	call	0	# fixup 00000394 REL32 GetTickCount
00000398	sub	eax, dword ptr [rip + 4197568]	# fixup 0000039a REL32 .bss
0000039e	cmp	eax, 5400000
000003a3	jb	35
000003a5	mov	rcx, qword ptr [rip + 4197540]	# fixup 000003a8 REL32 .bss
000003ac	xor	edx, edx
000003ae	call	0	# fixup 000003af REL32 WaitForSingleObject
000003b3	cmp	eax, 258
000003b8	{disp32} je	231
000003be	test	eax, eax
000003c0	{disp32} jne	216
000003c6	inc	ebx
000003c8	mov	rcx, qword ptr [rip + 4197420]	# fixup 000003cb REL32 .bss
000003cf	xor	edx, edx
000003d1	xor	r8d, r8d
000003d4	xor	r9d, r9d
000003d7	lea	rax, [rip + 4197564]	# fixup 000003da REL32 .bss
000003de	mov	qword ptr [rsp + 32], rax
000003e3	mov	qword ptr [rsp + 40], 0
000003ec	call	0	# fixup 000003ed REL32 PeekNamedPipe
000003f1	test	eax, eax
000003f3	je	93
000003f5	mov	r8d, dword ptr [rip + 4197564]	# fixup 000003f8 REL32 .bss
000003fc	test	r8d, r8d
000003ff	je	91
00000401	mov	eax, dword ptr [rip + 4194312]	# fixup 00000403 REL32 .bss
00000407	mov	edx, 4194304
0000040c	sub	edx, eax
0000040e	cmp	r8d, edx
00000411	{disp32} ja	149
00000417	lea	rdx, [rip]	# fixup 0000041a REL32 .bss
0000041e	add	rdx, rax
00000421	mov	rcx, qword ptr [rip + 4197420]	# fixup 00000424 REL32 .bss
00000428	lea	r9, [rip + 4197564]	# fixup 0000042b REL32 .bss
0000042f	mov	qword ptr [rsp + 32], 0
00000438	call	0	# fixup 00000439 REL32 ReadFile
0000043d	test	eax, eax
0000043f	je	93
00000441	mov	eax, dword ptr [rip + 4197564]	# fixup 00000443 REL32 .bss
00000447	add	dword ptr [rip + 4194312], eax	# fixup 00000449 REL32 .bss
0000044d	{disp32} jmp	-195
00000452	call	0	# fixup 00000453 REL32 GetLastError
00000457	cmp	eax, 109
0000045a	jne	85
0000045c	test	ebx, ebx
0000045e	jne	39
00000460	mov	rcx, qword ptr [rip + 4197540]	# fixup 00000463 REL32 .bss
00000467	mov	edx, 5
0000046c	call	0	# fixup 0000046d REL32 WaitForSingleObject
00000471	cmp	eax, 258
00000476	{disp32} je	-237
0000047c	test	eax, eax
0000047e	jne	30
00000480	inc	ebx
00000482	{disp32} jmp	-248
00000487	mov	rcx, qword ptr [rip + 4197540]	# fixup 0000048a REL32 .bss
0000048e	lea	rdx, [rip + 4194320]	# fixup 00000491 REL32 .bss
00000495	call	0	# fixup 00000496 REL32 GetExitCodeProcess
0000049a	test	eax, eax
0000049c	jne	59
0000049e	call	0	# fixup 0000049f REL32 GetLastError
000004a3	jmp	12
000004a5	mov	eax, 1460
000004aa	jmp	5
000004ac	mov	eax, 122
000004b1	mov	dword ptr [rip + 4194316], eax	# fixup 000004b3 REL32 .bss
000004b7	mov	rcx, qword ptr [rip + 4197540]	# fixup 000004ba REL32 .bss
000004be	mov	edx, 2
000004c3	call	0	# fixup 000004c4 REL32 TerminateProcess
000004c8	mov	rcx, qword ptr [rip + 4197540]	# fixup 000004cb REL32 .bss
000004cf	mov	edx, 1000
000004d4	call	0	# fixup 000004d5 REL32 WaitForSingleObject
000004d9	mov	rcx, qword ptr [rip + 4197540]	# fixup 000004dc REL32 .bss
000004e0	call	0	# fixup 000004e1 REL32 CloseHandle
000004e5	jmp	23
000004e7	call	0	# fixup 000004e8 REL32 GetLastError
000004ec	mov	dword ptr [rip + 4194316], eax	# fixup 000004ee REL32 .bss
000004f2	mov	rcx, qword ptr [rip + 4197428]	# fixup 000004f5 REL32 .bss
000004f9	call	0	# fixup 000004fa REL32 CloseHandle
000004fe	mov	rcx, qword ptr [rip + 4197420]	# fixup 00000501 REL32 .bss
00000505	call	0	# fixup 00000506 REL32 CloseHandle
0000050a	mov	eax, dword ptr [rip + 4194312]	# fixup 0000050c REL32 .bss
00000510	lea	rdx, [rip]	# fixup 00000513 REL32 .bss
00000517	mov	byte ptr [rdx + rax], 0
0000051b	jmp	18
0000051d	mov	eax, 206
00000522	jmp	5
00000524	call	0	# fixup 00000525 REL32 GetLastError
00000529	mov	dword ptr [rip + 4194316], eax	# fixup 0000052b REL32 .bss
0000052f	mov	eax, dword ptr [rip + 4194320]	# fixup 00000531 REL32 .bss
00000535	add	rsp, 80
00000539	pop	rdi
0000053a	pop	rsi
0000053b	pop	rbx
0000053c	ret
0000053d	sub	rsp, 56
00000541	mov	dword ptr [rsp + 40], edx
00000545	mov	rcx, r8
00000548	lea	rdx, [rip + 4200464]	# fixup 0000054b REL32 .bss
0000054f	mov	r8d, 1024
00000555	call	-1190
0000055a	mov	rcx, qword ptr [rip + 4197584]	# fixup 0000055d REL32 .bss
00000561	mov	edx, dword ptr [rsp + 40]
00000565	lea	r8, [rip + 4200464]	# fixup 00000568 REL32 .bss
0000056c	call	0	# fixup 0000056d REL32 SetDlgItemTextW
00000571	add	rsp, 56
00000575	ret
00000576	sub	rsp, 40
0000057a	mov	dword ptr [rsp + 32], r8d
0000057f	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000582 REL32 .bss
00000586	call	0	# fixup 00000587 REL32 GetDlgItem
0000058b	mov	rcx, rax
0000058e	mov	edx, dword ptr [rsp + 32]
00000592	call	0	# fixup 00000593 REL32 EnableWindow
00000597	add	rsp, 40
0000059b	ret
0000059c	sub	rsp, 56
000005a0	mov	qword ptr [rsp + 40], rdx
000005a5	cmp	word ptr [rcx], 0
000005a9	je	57
000005ab	mov	r8, rdx
000005ae	mov	edx, 260
000005b3	xor	r9d, r9d
000005b6	call	0	# fixup 000005b7 REL32 GetFullPathNameW
000005bb	test	eax, eax
000005bd	je	37
000005bf	cmp	eax, 260
000005c4	jae	30
000005c6	mov	rdx, qword ptr [rsp + 40]
000005cb	cmp	word ptr [rdx + 2*rax - 2], 92
000005d1	je	17
000005d3	xor	ecx, ecx
000005d5	cmp	word ptr [rdx + 2*rcx], 34
000005da	je	8
000005dc	inc	ecx
000005de	cmp	ecx, eax
000005e0	jb	-13
000005e2	jmp	2
000005e4	xor	eax, eax
000005e6	add	rsp, 56
000005ea	ret
000005eb	push	rbx
000005ec	push	rsi
000005ed	push	rdi
000005ee	sub	rsp, 32
000005f2	lea	rdx, [rip + 4199368]	# fixup 000005f5 REL32 .bss
000005f9	call	-98
000005fe	test	eax, eax
00000600	{disp32} je	226
00000606	lea	rsi, [rip + 4199368]	# fixup 00000609 REL32 .bss
0000060d	lea	rdi, [rsi + 2*rax]
00000611	cmp	rdi, rsi
00000614	{disp32} jbe	206
0000061a	sub	rdi, 2
0000061e	cmp	word ptr [rdi], 92
00000622	{disp32} je	192
00000628	cmp	word ptr [rdi], 46
0000062c	jne	-29
0000062e	xor	ebx, ebx
00000630	lea	rax, [rip + 2256]	# fixup 00000633 REL32 .rdata
00000637	mov	rdx, qword ptr [rax + 8*rbx]
0000063b	mov	rcx, rdi
0000063e	call	0	# fixup 0000063f REL32 lstrcmpiW
00000643	test	eax, eax
00000645	je	12
00000647	inc	ebx
00000649	cmp	ebx, 5
0000064c	jb	-30
0000064e	{disp32} jmp	149
00000653	mov	rcx, rsi
00000656	call	0	# fixup 00000657 REL32 GetFileAttributesW
0000065b	cmp	eax, -1
0000065e	{disp32} je	132
00000664	test	eax, 16
00000669	jne	125
0000066b	cmp	ebx, 4
0000066e	jne	2
00000670	dec	ebx
00000672	cmp	ebx, 2
00000675	jb	113
00000677	mov	dword ptr [rip + 4206616], ebx	# fixup 00000679 REL32 .bss
0000067d	lea	rdi, [rip + 4197808]	# fixup 00000680 REL32 .bss
00000684	mov	ecx, 65
00000689	rep		movsq	qword ptr es:[rdi], qword ptr [rsi]
0000068c	mov	rcx, qword ptr [rip + 4197584]	# fixup 0000068f REL32 .bss
00000693	mov	edx, 101
00000698	lea	r8, [rip + 4197808]	# fixup 0000069b REL32 .bss
0000069f	call	0	# fixup 000006a0 REL32 SetDlgItemTextW
000006a4	call	391
000006a9	call	304
000006ae	call	240
000006b3	cmp	ebx, 3
000006b6	je	7
000006b8	call	2099
000006bd	jmp	34
000006bf	mov	edx, 114
000006c4	lea	r8, [rip + 730]	# fixup 000006c7 REL32 .rdata
000006cb	call	-403
000006d0	mov	edx, 115
000006d5	lea	r8, [rip + 1054]	# fixup 000006d8 REL32 .rdata
000006dc	call	-420
000006e1	mov	eax, 1
000006e6	jmp	19
000006e8	mov	edx, 115
000006ed	lea	r8, [rip + 165]	# fixup 000006f0 REL32 .rdata
000006f4	call	-444
000006f9	xor	eax, eax
000006fb	add	rsp, 32
000006ff	pop	rdi
00000700	pop	rsi
00000701	pop	rbx
00000702	ret
00000703	sub	rsp, 40
00000707	lea	rdx, [rip + 4198848]	# fixup 0000070a REL32 .bss
0000070e	mov	r8d, 260
00000714	call	-1637
00000719	lea	rcx, [rip + 4198848]	# fixup 0000071c REL32 .bss
00000720	call	-314
00000725	add	rsp, 40
00000729	ret
0000072a	push	rdi
0000072b	sub	rsp, 32
0000072f	lea	rdi, [rip + 4197656]	# fixup 00000732 REL32 .bss
00000736	mov	ecx, 19
0000073b	xor	eax, eax
0000073d	rep		stosq	qword ptr es:[rdi], rax
00000740	lea	rcx, [rip + 4197656]	# fixup 00000743 REL32 .bss
00000747	mov	dword ptr [rcx], 152
0000074d	mov	rax, qword ptr [rip + 4197584]	# fixup 00000750 REL32 .bss
00000754	mov	qword ptr [rcx + 8], rax
00000758	lea	rax, [rip + 2125]	# fixup 0000075b REL32 .rdata
0000075f	mov	qword ptr [rcx + 24], rax
00000763	mov	dword ptr [rcx + 44], 1
0000076a	lea	rax, [rip + 4198848]	# fixup 0000076d REL32 .bss
00000771	mov	word ptr [rax], 0
00000776	mov	qword ptr [rcx + 48], rax
0000077a	mov	dword ptr [rcx + 56], 260
00000781	mov	dword ptr [rcx + 96], 530444
00000788	call	0	# fixup 00000789 REL32 GetOpenFileNameW
0000078d	test	eax, eax
0000078f	je	12
00000791	lea	rcx, [rip + 4198848]	# fixup 00000794 REL32 .bss
00000798	call	-434
0000079d	add	rsp, 32
000007a1	pop	rdi
000007a2	ret
000007a3	sub	rsp, 40
000007a7	mov	eax, dword ptr [rip + 4206616]	# fixup 000007a9 REL32 .bss
000007ad	cmp	eax, 3
000007b0	ja	39
000007b2	shl	eax, 2
000007b5	cmp	eax, 8
000007b8	jb	31
000007ba	mov	dword ptr [rip + 4206620], eax	# fixup 000007bc REL32 .bss
000007c0	shl	eax, 4
000007c3	lea	rdx, [rip + 2520]	# fixup 000007c6 REL32 .rdata
000007ca	mov	r8, qword ptr [rdx + rax + 8]
000007cf	mov	edx, 107
000007d4	call	-668
000007d9	add	rsp, 40
000007dd	ret
000007de	sub	rsp, 40
000007e2	mov	edx, 102
000007e7	mov	r8d, 1
000007ed	call	-636
000007f2	mov	edx, 103
000007f7	mov	r8d, 1
000007fd	call	-652
00000802	mov	edx, 104
00000807	mov	r8d, 1
0000080d	call	-668
00000812	xor	eax, eax
00000814	cmp	dword ptr [rip + 4206615], 4	# fixup 00000816 REL32 .bss
0000081b	setb	al
0000081e	mov	edx, 108
00000823	mov	r8d, eax
00000826	call	-693
0000082b	add	rsp, 40
0000082f	ret
00000830	sub	rsp, 40
00000834	mov	edx, 109
00000839	mov	r8d, 0
0000083f	call	-718
00000844	mov	edx, 111
00000849	mov	r8d, 0
0000084f	call	-734
00000854	mov	edx, 112
00000859	mov	r8d, 0
0000085f	call	-750
00000864	mov	edx, 113
00000869	mov	r8d, 0
0000086f	call	-766
00000874	mov	edx, 116
00000879	lea	r8, [rip + 164]	# fixup 0000087c REL32 .rdata
00000880	call	-840
00000885	mov	edx, 114
0000088a	lea	r8, [rip + 164]	# fixup 0000088d REL32 .rdata
00000891	call	-857
00000896	add	rsp, 40
0000089a	ret
0000089b	lea	r8, [rip + 2728]	# fixup 0000089e REL32 .rdata
000008a2	mov	edx, eax
000008a4	mov	ecx, 8
000008a9	rol	edx, 4
000008ac	mov	eax, edx
000008ae	and	eax, 15
000008b1	movzx	eax, byte ptr [r8 + rax]
000008b6	stosw
000008b8	dec	ecx
000008ba	jne	-19
000008bc	ret
000008bd	push	rdi
000008be	sub	rsp, 32
000008c2	mov	eax, dword ptr [rip + 4206612]	# fixup 000008c4 REL32 .bss
000008c8	dec	eax
000008ca	cmp	eax, 1
000008cd	jbe	101
000008cf	lea	rdi, [rip + 4198848]	# fixup 000008d2 REL32 .bss
000008d6	movabs	rax, 30399748463984706
000008e0	stosq
000008e2	mov	eax, 2949220
000008e7	stosd
000008e8	call	0	# fixup 000008e9 REL32 GetCurrentProcessId
000008ed	call	-87
000008f2	mov	ax, 45
000008f6	stosw
000008f8	call	0	# fixup 000008f9 REL32 GetTickCount
000008fd	call	-103
00000902	mov	ax, 45
00000906	stosw
00000908	inc	dword ptr [rip + 4206624]	# fixup 0000090a REL32 .bss
0000090e	mov	eax, dword ptr [rip + 4206624]	# fixup 00000910 REL32 .bss
00000914	call	-126
00000919	xor	eax, eax
0000091b	stosw
0000091d	lea	rcx, [rip + 4198848]	# fixup 00000920 REL32 .bss
00000924	lea	rdx, [rip + 4198328]	# fixup 00000927 REL32 .bss
0000092b	call	-916
00000930	test	eax, eax
00000932	je	45
00000934	lea	rcx, [rip + 4198328]	# fixup 00000937 REL32 .bss
0000093b	call	0	# fixup 0000093c REL32 lstrlenW
00000940	cmp	eax, 236
00000945	ja	24
00000947	lea	rcx, [rip + 4198328]	# fixup 0000094a REL32 .bss
0000094e	call	0	# fixup 0000094f REL32 GetFileAttributesW
00000953	cmp	eax, -1
00000956	jne	7
00000958	mov	eax, 1
0000095d	jmp	2
0000095f	xor	eax, eax
00000961	add	rsp, 32
00000965	pop	rdi
00000966	ret
00000967	sub	rsp, 72
0000096b	mov	al, 34
0000096d	stosb
0000096e	mov	r8, rcx
00000971	mov	r9d, 4294967295
00000977	mov	ecx, 65001
0000097c	mov	edx, 128
00000981	mov	qword ptr [rsp + 32], rdi
00000986	mov	qword ptr [rsp + 40], 800
0000098f	mov	qword ptr [rsp + 48], 0
00000998	mov	qword ptr [rsp + 56], 0
000009a1	call	0	# fixup 000009a2 REL32 WideCharToMultiByte
000009a6	test	eax, eax
000009a8	je	13
000009aa	lea	rdi, [rdi + rax - 1]
000009af	mov	al, 34
000009b1	stosb
000009b2	mov	eax, 1
000009b7	add	rsp, 72
000009bb	ret
000009bc	push	rsi
000009bd	push	rdi
000009be	sub	rsp, 56
000009c2	cmp	qword ptr [rip + 4197591], 0	# fixup 000009c5 REL32 .bss
000009ca	{disp32} jne	407
000009d0	cmp	dword ptr [rip + 4206615], 3	# fixup 000009d2 REL32 .bss
000009d7	{disp32} ja	394
000009dd	lea	rcx, [rip + 4194324]	# fixup 000009e0 REL32 .bss
000009e4	call	0	# fixup 000009e5 REL32 SetCurrentDirectoryW
000009e9	test	eax, eax
000009eb	{disp32} je	338
000009f1	call	-595
000009f6	call	-459
000009fb	call	-323
00000a00	test	eax, eax
00000a02	{disp32} je	315
00000a08	mov	eax, dword ptr [rip + 4206620]	# fixup 00000a0a REL32 .bss
00000a0e	mov	dword ptr [rip + 4206632], eax	# fixup 00000a10 REL32 .bss
00000a14	shl	eax, 4
00000a17	lea	rsi, [rip + 2520]	# fixup 00000a1a REL32 .rdata
00000a1e	mov	rsi, qword ptr [rsi + rax]
00000a22	lea	rdi, [rip + 4202512]	# fixup 00000a25 REL32 .bss
00000a29	lodsb
00000a2a	test	al, al
00000a2c	je	3
00000a2e	stosb
00000a2f	jmp	-8
00000a31	lea	rcx, [rip + 4197808]	# fixup 00000a34 REL32 .bss
00000a38	call	-214
00000a3d	test	eax, eax
00000a3f	{disp32} je	254
00000a45	mov	al, 32
00000a47	stosb
00000a48	lea	rcx, [rip + 4198328]	# fixup 00000a4b REL32 .bss
00000a4f	call	-237
00000a54	test	eax, eax
00000a56	{disp32} je	231
00000a5c	xor	eax, eax
00000a5e	stosb
00000a5f	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000a62 REL32 .bss
00000a66	mov	edx, 116
00000a6b	lea	r8, [rip + 4198328]	# fixup 00000a6e REL32 .bss
00000a72	call	0	# fixup 00000a73 REL32 SetDlgItemTextW
00000a77	mov	dword ptr [rip + 4206624], 0	# fixup 00000a79 REL32 .bss
00000a81	mov	dword ptr [rip + 4194308], 0	# fixup 00000a83 REL32 .bss
00000a8b	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000a8e REL32 .bss
00000a92	mov	edx, 33
00000a97	mov	r8d, 160
00000a9d	xor	r9d, r9d
00000aa0	call	0	# fixup 00000aa1 REL32 SetTimer
00000aa5	test	rax, rax
00000aa8	{disp32} je	149
00000aae	xor	ecx, ecx
00000ab0	xor	edx, edx
00000ab2	lea	r8, [rip + 181]
00000ab9	xor	r9d, r9d
00000abc	mov	qword ptr [rsp + 32], 0
00000ac5	mov	qword ptr [rsp + 40], 0
00000ace	call	0	# fixup 00000acf REL32 CreateThread
00000ad3	test	rax, rax
00000ad6	je	90
00000ad8	mov	qword ptr [rip + 4197592], rax	# fixup 00000adb REL32 .bss
00000adf	mov	edx, 108
00000ae4	mov	r8d, 0
00000aea	call	-1401
00000aef	mov	edx, 102
00000af4	mov	r8d, 0
00000afa	call	-1417
00000aff	mov	edx, 103
00000b04	mov	r8d, 0
00000b0a	call	-1433
00000b0f	mov	edx, 104
00000b14	mov	r8d, 0
00000b1a	call	-1449
00000b1f	mov	edx, 115
00000b24	lea	r8, [rip + 1307]	# fixup 00000b27 REL32 .rdata
00000b2b	call	-1523
00000b30	jmp	53
00000b32	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000b35 REL32 .bss
00000b39	mov	edx, 33
00000b3e	call	0	# fixup 00000b3f REL32 KillTimer
00000b43	mov	edx, 115
00000b48	lea	r8, [rip + 1234]	# fixup 00000b4b REL32 .rdata
00000b4f	call	-1559
00000b54	cmp	dword ptr [rip + 4206611], 0	# fixup 00000b56 REL32 .bss
00000b5b	je	10
00000b5d	mov	ecx, 2
00000b62	call	0	# fixup 00000b63 REL32 PostQuitMessage
00000b67	add	rsp, 56
00000b6b	pop	rdi
00000b6c	pop	rsi
00000b6d	ret
00000b6e	lea	rcx, [rip + 4202512]	# fixup 00000b71 REL32 .bss
00000b75	xor	edx, edx
00000b77	{disp32} jmp	-2549
00000b7c	sub	rsp, 40
00000b80	mov	rcx, qword ptr [rip + 4197592]	# fixup 00000b83 REL32 .bss
00000b87	test	rcx, rcx
00000b8a	{disp32} je	255
00000b90	xor	edx, edx
00000b92	call	0	# fixup 00000b93 REL32 WaitForSingleObject
00000b97	cmp	eax, 258
00000b9c	jne	34
00000b9e	mov	eax, dword ptr [rip + 4194312]	# fixup 00000ba0 REL32 .bss
00000ba4	cmp	eax, dword ptr [rip + 4206628]	# fixup 00000ba6 REL32 .bss
00000baa	{disp32} je	223
00000bb0	mov	dword ptr [rip + 4206628], eax	# fixup 00000bb2 REL32 .bss
00000bb6	call	697
00000bbb	{disp32} jmp	207
00000bc0	test	eax, eax
00000bc2	{disp32} jne	199
00000bc8	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000bcb REL32 .bss
00000bcf	mov	edx, 33
00000bd4	call	0	# fixup 00000bd5 REL32 KillTimer
00000bd9	mov	rcx, qword ptr [rip + 4197592]	# fixup 00000bdc REL32 .bss
00000be0	call	0	# fixup 00000be1 REL32 CloseHandle
00000be5	mov	qword ptr [rip + 4197588], 0	# fixup 00000be8 REL32 .bss
00000bf0	call	-1047
00000bf5	mov	edx, 109
00000bfa	mov	r8d, 1
00000c00	call	-1679
00000c05	call	618
00000c0a	call	399
00000c0f	call	128
00000c14	mov	eax, dword ptr [rip + 4206612]	# fixup 00000c16 REL32 .bss
00000c1a	dec	eax
00000c1c	cmp	eax, 1
00000c1f	ja	110
00000c21	cmp	dword ptr [rip + 4194319], 0	# fixup 00000c23 REL32 .bss
00000c28	jne	91
00000c2a	test	eax, eax
00000c2c	jne	83
00000c2e	mov	dword ptr [rsp + 32], 111
00000c36	cmp	dword ptr [rip + 4206615], 2	# fixup 00000c38 REL32 .bss
00000c3d	jae	8
00000c3f	mov	dword ptr [rsp + 32], 110
00000c47	mov	ecx, dword ptr [rsp + 32]
00000c4b	call	706
00000c50	cmp	dword ptr [rip + 4206643], 0	# fixup 00000c52 REL32 .bss
00000c57	je	44
00000c59	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000c5c REL32 .bss
00000c60	mov	edx, 114
00000c65	call	0	# fixup 00000c66 REL32 GetDlgItem
00000c6a	mov	rcx, rax
00000c6d	call	0	# fixup 00000c6e REL32 GetWindowTextLengthW
00000c72	test	eax, eax
00000c74	je	15
00000c76	inc	dword ptr [rsp + 32]
00000c7a	cmp	dword ptr [rsp + 32], 112
00000c7f	jbe	-58
00000c81	xor	ecx, ecx
00000c83	jmp	5
00000c85	mov	ecx, 1
00000c8a	call	0	# fixup 00000c8b REL32 PostQuitMessage
00000c8f	add	rsp, 40
00000c93	ret
00000c94	sub	rsp, 40
00000c98	mov	eax, dword ptr [rip + 4194320]	# fixup 00000c9a REL32 .bss
00000c9e	cmp	eax, -1
00000ca1	jne	56
00000ca3	mov	eax, dword ptr [rip + 4194316]	# fixup 00000ca5 REL32 .bss
00000ca9	cmp	eax, 1460
00000cae	je	24
00000cb0	cmp	eax, 122
00000cb3	je	19
00000cb5	mov	edx, 115
00000cba	lea	r8, [rip + 1234]	# fixup 00000cbd REL32 .rdata
00000cc1	call	-1929
00000cc6	jmp	87
00000cc8	mov	edx, 115
00000ccd	lea	r8, [rip + 1478]	# fixup 00000cd0 REL32 .rdata
00000cd4	call	-1948
00000cd9	jmp	68
00000cdb	test	eax, eax
00000cdd	je	19
00000cdf	mov	edx, 115
00000ce4	lea	r8, [rip + 1408]	# fixup 00000ce7 REL32 .rdata
00000ceb	call	-1971
00000cf0	jmp	45
00000cf2	cmp	dword ptr [rip + 4206631], 12	# fixup 00000cf4 REL32 .bss
00000cf9	jne	19
00000cfb	mov	edx, 115
00000d00	lea	r8, [rip + 1612]	# fixup 00000d03 REL32 .rdata
00000d07	call	-1999
00000d0c	jmp	17
00000d0e	mov	edx, 115
00000d13	lea	r8, [rip + 1530]	# fixup 00000d16 REL32 .rdata
00000d1a	call	-2018
00000d1f	add	rsp, 40
00000d23	ret
00000d24	push	rdi
00000d25	sub	rsp, 32
00000d29	sub	ecx, 110
00000d2c	cmp	ecx, 2
00000d2f	ja	101
00000d31	mov	edi, ecx
00000d33	lea	rcx, [rip + 4199888]	# fixup 00000d36 REL32 .bss
00000d3a	lea	rdx, [rip + 4198328]	# fixup 00000d3d REL32 .bss
00000d41	call	0	# fixup 00000d42 REL32 lstrcpyW
00000d46	lea	rcx, [rip + 4199888]	# fixup 00000d49 REL32 .bss
00000d4d	call	0	# fixup 00000d4e REL32 lstrlenW
00000d52	lea	rdx, [rip + 4199888]	# fixup 00000d55 REL32 .bss
00000d59	lea	rdx, [rdx + 2*rax]
00000d5d	lea	rcx, [rip + 2792]	# fixup 00000d60 REL32 .rdata
00000d64	mov	rcx, qword ptr [rcx + 8*rdi]
00000d68	mov	r8d, 32
00000d6e	call	-3263
00000d73	test	eax, eax
00000d75	je	31
00000d77	lea	rcx, [rip + 4199888]	# fixup 00000d7a REL32 .bss
00000d7e	call	0	# fixup 00000d7f REL32 GetFileAttributesW
00000d83	cmp	eax, -1
00000d86	je	14
00000d88	test	eax, 16
00000d8d	jne	7
00000d8f	mov	eax, 1
00000d94	jmp	2
00000d96	xor	eax, eax
00000d98	add	rsp, 32
00000d9c	pop	rdi
00000d9d	ret
00000d9e	push	rbx
00000d9f	sub	rsp, 32
00000da3	lea	rcx, [rip + 4198328]	# fixup 00000da6 REL32 .bss
00000daa	call	0	# fixup 00000dab REL32 GetFileAttributesW
00000daf	cmp	eax, -1
00000db2	je	52
00000db4	test	eax, 16
00000db9	je	45
00000dbb	mov	edx, 113
00000dc0	mov	r8d, 1
00000dc6	call	-2133
00000dcb	mov	ebx, 111
00000dd0	mov	ecx, ebx
00000dd2	call	-179
00000dd7	mov	edx, ebx
00000dd9	mov	r8d, eax
00000ddc	call	-2155
00000de1	inc	ebx
00000de3	cmp	ebx, 112
00000de6	jbe	-24
00000de8	add	rsp, 32
00000dec	pop	rbx
00000ded	ret
00000dee	push	rsi
00000def	push	rdi
00000df0	sub	rsp, 56
00000df4	lea	rdi, [rip + 5255228]	# fixup 00000df7 REL32 .bss
00000dfb	test	r9d, r9d
00000dfe	je	81
00000e00	lea	rsi, [rip + 9449552]	# fixup 00000e03 REL32 .bss
00000e07	mov	ecx, 65001
00000e0c	xor	edx, edx
00000e0e	mov	qword ptr [rsp + 32], rsi
00000e13	mov	qword ptr [rsp + 40], 1048576
00000e1c	call	0	# fixup 00000e1d REL32 MultiByteToWideChar
00000e21	test	eax, eax
00000e23	je	44
00000e25	mov	ecx, eax
00000e27	xor	edx, edx
00000e29	lodsw
00000e2b	test	ax, ax
00000e2e	jne	4
00000e30	mov	ax, 65533
00000e34	cmp	ax, 10
00000e38	jne	15
00000e3a	cmp	dx, 13
00000e3e	je	9
00000e40	mov	word ptr [rdi], 13
00000e45	add	rdi, 2
00000e49	stosw
00000e4b	mov	edx, eax
00000e4d	dec	ecx
00000e4f	jne	-40
00000e51	xor	eax, eax
00000e53	stosw
00000e55	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000e58 REL32 .bss
00000e5c	mov	edx, 114
00000e61	lea	r8, [rip + 5255228]	# fixup 00000e64 REL32 .bss
00000e68	call	0	# fixup 00000e69 REL32 SetDlgItemTextW
00000e6d	add	rsp, 56
00000e71	pop	rdi
00000e72	pop	rsi
00000e73	ret
00000e74	sub	rsp, 40
00000e78	mov	r9d, dword ptr [rip + 4194312]	# fixup 00000e7b REL32 .bss
00000e7f	lea	r8, [rip]	# fixup 00000e82 REL32 .bss
00000e86	cmp	r9d, 1048576
00000e8d	jbe	14
00000e8f	lea	r8, [r8 + r9 - 1048576]
00000e97	mov	r9d, 1048576
00000e9d	call	-180
00000ea2	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000ea5 REL32 .bss
00000ea9	mov	edx, 114
00000eae	mov	r8d, 177
00000eb4	mov	r9d, 2147483647
00000eba	mov	qword ptr [rsp + 32], 2147483647
00000ec3	call	0	# fixup 00000ec4 REL32 SendDlgItemMessageW
00000ec8	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000ecb REL32 .bss
00000ecf	mov	edx, 114
00000ed4	mov	r8d, 183
00000eda	xor	r9d, r9d
00000edd	mov	qword ptr [rsp + 32], 0
00000ee6	call	0	# fixup 00000ee7 REL32 SendDlgItemMessageW
00000eeb	add	rsp, 40
00000eef	ret
00000ef0	push	rbx
00000ef1	sub	rsp, 64
00000ef5	mov	dword ptr [rsp + 56], 1
00000efd	lea	rcx, [rip + 4199888]	# fixup 00000f00 REL32 .bss
00000f04	lea	rdx, [rip + 4197808]	# fixup 00000f07 REL32 .bss
00000f0b	call	0	# fixup 00000f0c REL32 lstrcpyW
00000f10	jmp	26
00000f12	push	rbx
00000f13	sub	rsp, 64
00000f17	mov	dword ptr [rsp + 56], 0
00000f1f	call	-512
00000f24	test	eax, eax
00000f26	{disp32} je	237
00000f2c	mov	dword ptr [rip + 4206640], 0	# fixup 00000f2e REL32 .bss
00000f36	lea	rcx, [rip + 4199888]	# fixup 00000f39 REL32 .bss
00000f3d	mov	edx, 2147483648
00000f42	mov	r8d, 1
00000f48	xor	r9d, r9d
00000f4b	mov	qword ptr [rsp + 32], 3
00000f54	mov	qword ptr [rsp + 40], 128
00000f5d	mov	qword ptr [rsp + 48], 0
00000f66	call	0	# fixup 00000f67 REL32 CreateFileW
00000f6b	cmp	rax, -1
00000f6f	{disp32} je	164
00000f75	mov	rbx, rax
00000f78	mov	rcx, rax
00000f7b	lea	rdx, [rip + 4206648]	# fixup 00000f7e REL32 .bss
00000f82	mov	r8d, 1048577
00000f88	lea	r9, [rip + 4206644]	# fixup 00000f8b REL32 .bss
00000f8f	mov	qword ptr [rsp + 32], 0
00000f98	call	0	# fixup 00000f99 REL32 ReadFile
00000f9d	mov	rcx, rbx
00000fa0	mov	ebx, eax
00000fa2	call	0	# fixup 00000fa3 REL32 CloseHandle
00000fa7	test	ebx, ebx
00000fa9	je	110
00000fab	mov	r9d, dword ptr [rip + 4206644]	# fixup 00000fae REL32 .bss
00000fb2	cmp	r9d, 1048576
00000fb9	jbe	6
00000fbb	mov	r9d, 1048576
00000fc1	lea	r8, [rip + 4206648]	# fixup 00000fc4 REL32 .bss
00000fc8	call	-479
00000fcd	cmp	dword ptr [rip + 4206640], 1048576	# fixup 00000fcf REL32 .bss
00000fd7	ja	45
00000fd9	cmp	dword ptr [rsp + 56], 0
00000fde	je	19
00000fe0	mov	edx, 115
00000fe5	lea	r8, [rip + 654]	# fixup 00000fe8 REL32 .rdata
00000fec	call	-2740
00000ff1	jmp	108
00000ff3	mov	edx, 115
00000ff8	lea	r8, [rip + 1761]	# fixup 00000ffb REL32 .rdata
00000fff	call	-2759
00001004	jmp	89
00001006	mov	edx, 115
0000100b	lea	r8, [rip + 1813]	# fixup 0000100e REL32 .rdata
00001012	call	-2778
00001017	jmp	70
00001019	mov	dword ptr [rip + 4206640], 0	# fixup 0000101b REL32 .bss
00001023	mov	edx, 114
00001028	lea	r8, [rip + 164]	# fixup 0000102b REL32 .rdata
0000102f	call	-2807
00001034	cmp	dword ptr [rsp + 56], 0
00001039	je	19
0000103b	mov	edx, 115
00001040	lea	r8, [rip + 1130]	# fixup 00001043 REL32 .rdata
00001047	call	-2831
0000104c	jmp	17
0000104e	mov	edx, 115
00001053	lea	r8, [rip + 1709]	# fixup 00001056 REL32 .rdata
0000105a	call	-2850
0000105f	add	rsp, 64
00001063	pop	rbx
00001064	ret
00001065	sub	rsp, 56
00001069	lea	rcx, [rip + 4198328]	# fixup 0000106c REL32 .bss
00001070	call	0	# fixup 00001071 REL32 GetFileAttributesW
00001075	cmp	eax, -1
00001078	je	55
0000107a	test	eax, 16
0000107f	je	48
00001081	mov	rcx, qword ptr [rip + 4197584]	# fixup 00001084 REL32 .bss
00001088	xor	edx, edx
0000108a	lea	r8, [rip + 4198328]	# fixup 0000108d REL32 .bss
00001091	xor	r9d, r9d
00001094	mov	qword ptr [rsp + 32], 0
0000109d	mov	qword ptr [rsp + 40], 1
000010a6	call	0	# fixup 000010a7 REL32 ShellExecuteW
000010ab	cmp	rax, 32
000010af	ja	17
000010b1	mov	edx, 115
000010b6	lea	r8, [rip + 1923]	# fixup 000010b9 REL32 .rdata
000010bd	call	-2949
000010c2	add	rsp, 56
000010c6	ret
000010c7	movzx	eax, byte ptr [rdx]
000010ca	cmp	word ptr [rcx], ax
000010cd	jne	13
000010cf	test	eax, eax
000010d1	je	9
000010d3	add	rcx, 2
000010d7	inc	rdx
000010da	jmp	-21
000010dc	ret
000010dd	and	rsp, -16
000010e1	sub	rsp, 64
000010e5	cld
000010e6	mov	dword ptr [rip + 4206612], 4	# fixup 000010e8 REL32 .bss
000010f0	call	0	# fixup 000010f1 REL32 GetCommandLineW
000010f5	mov	rcx, rax
000010f8	lea	rdx, [rip + 4206608]	# fixup 000010fb REL32 .bss
000010ff	call	0	# fixup 00001100 REL32 CommandLineToArgvW
00001104	test	rax, rax
00001107	{disp32} je	512
0000110d	mov	rbx, rax
00001110	mov	qword ptr [rip + 4197600], rax	# fixup 00001113 REL32 .bss
00001117	mov	eax, dword ptr [rip + 4206608]	# fixup 00001119 REL32 .bss
0000111d	cmp	eax, 1
00001120	{disp32} je	178
00001126	cmp	eax, 2
00001129	{disp32} je	135
0000112f	cmp	eax, 3
00001132	jne	58
00001134	mov	rcx, qword ptr [rbx + 8]
00001138	lea	rdx, [rip + 2117]	# fixup 0000113b REL32 .rdata
0000113f	call	-125
00001144	{disp32} jne	451
0000114a	mov	dword ptr [rip + 4206608], 1	# fixup 0000114c REL32 .bss
00001154	mov	rcx, qword ptr [rbx + 16]
00001158	lea	rdx, [rip + 4198328]	# fixup 0000115b REL32 .bss
0000115f	call	-3016
00001164	test	eax, eax
00001166	{disp32} je	417
0000116c	jmp	106
0000116e	cmp	eax, 4
00001171	jne	62
00001173	mov	rcx, qword ptr [rbx + 8]
00001177	lea	rdx, [rip + 2104]	# fixup 0000117a REL32 .rdata
0000117e	call	-188
00001183	{disp32} jne	388
00001189	mov	dword ptr [rip + 4206608], 1	# fixup 0000118b REL32 .bss
00001193	mov	rcx, qword ptr [rbx + 24]
00001197	lea	rdx, [rip + 4198328]	# fixup 0000119a REL32 .bss
0000119e	call	-3079
000011a3	test	eax, eax
000011a5	{disp32} je	354
000011ab	mov	rcx, qword ptr [rbx + 16]
000011af	jmp	9
000011b1	{disp32} jmp	343
000011b6	mov	rcx, qword ptr [rbx + 8]
000011ba	lea	rdx, [rip + 4198848]	# fixup 000011bd REL32 .bss
000011c1	call	-3114
000011c6	test	eax, eax
000011c8	{disp32} je	319
000011ce	mov	dword ptr [rip + 4206636], 1	# fixup 000011d0 REL32 .bss
000011d8	mov	rcx, qword ptr [rip + 4197600]	# fixup 000011db REL32 .bss
000011df	call	0	# fixup 000011e0 REL32 LocalFree
000011e4	call	-4362
000011e9	test	eax, eax
000011eb	{disp32} je	227
000011f1	xor	ecx, ecx
000011f3	call	0	# fixup 000011f4 REL32 GetModuleHandleW
000011f8	mov	rcx, rax
000011fb	mov	edx, 100
00001200	xor	r8d, r8d
00001203	lea	r9, [rip + 269]
0000120a	mov	qword ptr [rsp + 32], 0
00001213	call	0	# fixup 00001214 REL32 CreateDialogParamW
00001218	test	rax, rax
0000121b	{disp32} je	179
00001221	cmp	dword ptr [rip + 4206611], 0	# fixup 00001223 REL32 .bss
00001228	je	20
0000122a	cmp	dword ptr [rip + 4206615], 3	# fixup 0000122c REL32 .bss
00001231	{disp32} ja	214
00001237	call	-2176
0000123c	jmp	29
0000123e	mov	rcx, qword ptr [rip + 4197584]	# fixup 00001241 REL32 .bss
00001245	mov	edx, 5
0000124a	call	0	# fixup 0000124b REL32 ShowWindow
0000124f	mov	rcx, qword ptr [rip + 4197584]	# fixup 00001252 REL32 .bss
00001256	call	0	# fixup 00001257 REL32 UpdateWindow
0000125b	lea	rcx, [rip + 4197608]	# fixup 0000125e REL32 .bss
00001262	xor	edx, edx
00001264	xor	r8d, r8d
00001267	xor	r9d, r9d
0000126a	call	0	# fixup 0000126b REL32 GetMessageW
0000126f	test	eax, eax
00001271	{disp32} js	150
00001277	je	49
00001279	mov	rcx, qword ptr [rip + 4197584]	# fixup 0000127c REL32 .bss
00001280	lea	rdx, [rip + 4197608]	# fixup 00001283 REL32 .bss
00001287	call	0	# fixup 00001288 REL32 IsDialogMessageW
0000128c	test	eax, eax
0000128e	jne	-53
00001290	lea	rcx, [rip + 4197608]	# fixup 00001293 REL32 .bss
00001297	call	0	# fixup 00001298 REL32 TranslateMessage
0000129c	lea	rcx, [rip + 4197608]	# fixup 0000129f REL32 .bss
000012a3	call	0	# fixup 000012a4 REL32 DispatchMessageW
000012a8	jmp	-79
000012aa	mov	ebx, dword ptr [rip + 4197624]	# fixup 000012ac REL32 .bss
000012b0	mov	rcx, qword ptr [rip + 4197584]	# fixup 000012b3 REL32 .bss
000012b7	call	0	# fixup 000012b8 REL32 DestroyWindow
000012bc	mov	rcx, qword ptr [rip + 11546712]	# fixup 000012bf REL32 .bss
000012c3	test	rcx, rcx
000012c6	je	5
000012c8	call	0	# fixup 000012c9 REL32 DeleteObject
000012cd	mov	ecx, ebx
000012cf	call	0	# fixup 000012d0 REL32 ExitProcess
000012d4	cmp	dword ptr [rip + 4206611], 0	# fixup 000012d6 REL32 .bss
000012db	jne	48
000012dd	lea	rcx, [rip + 1185]	# fixup 000012e0 REL32 .rdata
000012e4	lea	rdx, [rip + 4200464]	# fixup 000012e7 REL32 .bss
000012eb	mov	r8d, 1024
000012f1	call	-4674
000012f6	xor	ecx, ecx
000012f8	lea	rdx, [rip + 4200464]	# fixup 000012fb REL32 .bss
000012ff	xor	r8d, r8d
00001302	mov	r9d, 16
00001308	call	0	# fixup 00001309 REL32 MessageBoxW
0000130d	mov	ecx, 2
00001312	call	0	# fixup 00001313 REL32 ExitProcess
00001317	push	rbx
00001318	push	rsi
00001319	push	rdi
0000131a	sub	rsp, 112
0000131e	mov	rbx, rcx
00001321	cmp	edx, 272
00001327	{disp32} je	531
0000132d	cmp	edx, 36
00001330	{disp32} je	1060
00001336	cmp	edx, 5
00001339	{disp32} je	1101
0000133f	cmp	edx, 16
00001342	{disp32} je	449
00001348	cmp	edx, 275
0000134e	{disp32} je	260
00001354	cmp	edx, 563
0000135a	{disp32} je	268
00001360	cmp	edx, 273
00001366	{disp32} jne	451
0000136c	cmp	r8d, 2
00001370	{disp32} je	403
00001376	cmp	qword ptr [rip + 4197591], 0	# fixup 00001379 REL32 .bss
0000137e	{disp32} jne	427
00001384	cmp	r8d, 102
00001388	{disp32} je	133
0000138e	cmp	r8d, 103
00001392	{disp32} je	133
00001398	cmp	r8d, 104
0000139c	{disp32} je	145
000013a2	cmp	r8d, 108
000013a6	{disp32} je	162
000013ac	cmp	r8d, 109
000013b0	je	49
000013b2	cmp	r8d, 113
000013b6	je	33
000013b8	cmp	r8d, 111
000013bc	{disp32} jb	365
000013c2	cmp	r8d, 112
000013c6	{disp32} ja	355
000013cc	mov	ecx, r8d
000013cf	call	-1218
000013d4	{disp32} jmp	346
000013d9	call	-889
000013de	{disp32} jmp	336
000013e3	call	-1396
000013e8	call	-1881
000013ed	cmp	dword ptr [rip + 4194308], 1048576	# fixup 000013ef REL32 .bss
000013f7	{disp32} jbe	310
000013fd	mov	edx, 115
00001402	lea	r8, [rip + 1877]	# fixup 00001405 REL32 .rdata
00001409	call	-3793
0000140e	{disp32} jmp	288
00001413	call	-3310
00001418	{disp32} jmp	278
0000141d	lea	rcx, [rip + 2068]	# fixup 00001420 REL32 .rdata
00001424	call	-3366
00001429	test	eax, eax
0000142b	{disp32} je	258
00001431	jmp	17
00001433	lea	rcx, [rip + 2087]	# fixup 00001436 REL32 .rdata
0000143a	call	-3388
0000143f	{disp32} jmp	239
00001444	call	-3238
00001449	{disp32} jmp	229
0000144e	call	-2711
00001453	{disp32} jmp	219
00001458	cmp	r8d, 33
0000145c	{disp32} jne	205
00001462	call	-2283
00001467	{disp32} jmp	199
0000146c	mov	rsi, r8
0000146f	cmp	qword ptr [rip + 4197591], 0	# fixup 00001472 REL32 .bss
00001477	{disp32} jne	130
0000147d	mov	rcx, rsi
00001480	mov	edx, 4294967295
00001485	xor	r8d, r8d
00001488	xor	r9d, r9d
0000148b	call	0	# fixup 0000148c REL32 DragQueryFileW
00001490	cmp	eax, 1
00001493	jne	70
00001495	mov	rcx, rsi
00001498	xor	edx, edx
0000149a	xor	r8d, r8d
0000149d	xor	r9d, r9d
000014a0	call	0	# fixup 000014a1 REL32 DragQueryFileW
000014a5	test	eax, eax
000014a7	je	69
000014a9	cmp	eax, 260
000014ae	jae	62
000014b0	mov	edi, eax
000014b2	mov	rcx, rsi
000014b5	xor	edx, edx
000014b7	lea	r8, [rip + 4198848]	# fixup 000014ba REL32 .bss
000014be	mov	r9d, 260
000014c4	call	0	# fixup 000014c5 REL32 DragQueryFileW
000014c9	cmp	eax, edi
000014cb	jne	33
000014cd	lea	rcx, [rip + 4198848]	# fixup 000014d0 REL32 .bss
000014d4	call	-3822
000014d9	jmp	36
000014db	mov	edx, 115
000014e0	lea	r8, [rip + 253]	# fixup 000014e3 REL32 .rdata
000014e7	call	-4015
000014ec	jmp	17
000014ee	mov	edx, 115
000014f3	lea	r8, [rip + 165]	# fixup 000014f6 REL32 .rdata
000014fa	call	-4034
000014ff	mov	rcx, rsi
00001502	call	0	# fixup 00001503 REL32 DragFinish
00001507	jmp	42
00001509	cmp	qword ptr [rip + 4197591], 0	# fixup 0000150c REL32 .bss
00001511	jne	9
00001513	xor	ecx, ecx
00001515	call	0	# fixup 00001516 REL32 PostQuitMessage
0000151a	jmp	23
0000151c	mov	edx, 115
00001521	lea	r8, [rip + 1356]	# fixup 00001524 REL32 .rdata
00001528	call	-4080
0000152d	jmp	4
0000152f	xor	eax, eax
00001531	jmp	5
00001533	mov	eax, 1
00001538	add	rsp, 112
0000153c	pop	rdi
0000153d	pop	rsi
0000153e	pop	rbx
0000153f	ret
00001540	mov	qword ptr [rip + 4197584], rbx	# fixup 00001543 REL32 .bss
00001547	call	358
0000154c	mov	rcx, rbx
0000154f	mov	edx, 1
00001554	call	0	# fixup 00001555 REL32 DragAcceptFiles
00001559	mov	rcx, rbx
0000155c	call	0	# fixup 0000155d REL32 GetDC
00001561	mov	rsi, rax
00001564	mov	rcx, rax
00001567	mov	edx, 90
0000156c	call	0	# fixup 0000156d REL32 GetDeviceCaps
00001571	mov	edi, eax
00001573	mov	rcx, rbx
00001576	mov	rdx, rsi
00001579	call	0	# fixup 0000157a REL32 ReleaseDC
0000157e	mov	ecx, 4294967286
00001583	mov	edx, edi
00001585	mov	r8d, 72
0000158b	call	0	# fixup 0000158c REL32 MulDiv
00001590	mov	ecx, eax
00001592	xor	edx, edx
00001594	xor	r8d, r8d
00001597	xor	r9d, r9d
0000159a	mov	qword ptr [rsp + 32], 400
000015a3	mov	qword ptr [rsp + 40], 0
000015ac	mov	qword ptr [rsp + 48], 0
000015b5	mov	qword ptr [rsp + 56], 0
000015be	mov	qword ptr [rsp + 64], 1
000015c7	mov	qword ptr [rsp + 72], 0
000015d0	mov	qword ptr [rsp + 80], 0
000015d9	mov	qword ptr [rsp + 88], 0
000015e2	mov	qword ptr [rsp + 96], 0
000015eb	lea	rax, [rip + 2816]	# fixup 000015ee REL32 .rdata
000015f2	mov	qword ptr [rsp + 104], rax
000015f7	call	0	# fixup 000015f8 REL32 CreateFontW
000015fc	mov	qword ptr [rip + 11546712], rax	# fixup 000015ff REL32 .bss
00001603	test	rax, rax
00001606	je	31
00001608	mov	rcx, rbx
0000160b	mov	edx, 114
00001610	mov	r8d, 48
00001616	mov	r9, rax
00001619	mov	qword ptr [rsp + 32], 0
00001622	call	0	# fixup 00001623 REL32 SendDlgItemMessageW
00001627	mov	rcx, rbx
0000162a	mov	edx, 114
0000162f	mov	r8d, 197
00001635	mov	r9d, 2097153
0000163b	mov	qword ptr [rsp + 32], 0
00001644	call	0	# fixup 00001645 REL32 SendDlgItemMessageW
00001649	call	-3614
0000164e	call	-3701
00001653	cmp	dword ptr [rip + 4206639], 0	# fixup 00001655 REL32 .bss
0000165a	jne	69
0000165c	cmp	dword ptr [rip + 4206611], 1	# fixup 0000165e REL32 .bss
00001663	{disp32} je	-566
00001669	mov	edx, 107
0000166e	lea	r8, [rip + 1978]	# fixup 00001671 REL32 .rdata
00001675	call	-4413
0000167a	mov	edx, 115
0000167f	lea	r8, [rip + 287]	# fixup 00001682 REL32 .rdata
00001686	call	-4430
0000168b	mov	edx, 114
00001690	lea	r8, [rip + 345]	# fixup 00001693 REL32 .rdata
00001697	call	-4447
0000169c	{disp32} jmp	-366
000016a1	lea	rcx, [rip + 4198848]	# fixup 000016a4 REL32 .bss
000016a8	call	-4290
000016ad	{disp32} jmp	-383
000016b2	push	rsi
000016b3	push	rdi
000016b4	push	rbx
000016b5	sub	rsp, 32
000016b9	mov	rcx, qword ptr [rip + 4197584]	# fixup 000016bc REL32 .bss
000016c0	lea	rdx, [rip + 11547000]	# fixup 000016c3 REL32 .bss
000016c7	call	0	# fixup 000016c8 REL32 GetWindowRect
000016cc	mov	rcx, qword ptr [rip + 4197584]	# fixup 000016cf REL32 .bss
000016d3	lea	rdx, [rip + 11546984]	# fixup 000016d6 REL32 .bss
000016da	call	0	# fixup 000016db REL32 GetClientRect
000016df	lea	rsi, [rip + 2836]	# fixup 000016e2 REL32 .rdata
000016e6	lea	rdi, [rip + 11546720]	# fixup 000016e9 REL32 .bss
000016ed	mov	ebx, 11
000016f2	mov	rcx, qword ptr [rip + 4197584]	# fixup 000016f5 REL32 .bss
000016f9	mov	edx, dword ptr [rsi]
000016fb	call	0	# fixup 000016fc REL32 GetDlgItem
00001700	test	rax, rax
00001703	je	77
00001705	mov	qword ptr [rdi], rax
00001708	mov	rcx, rax
0000170b	lea	rdx, [rdi + 8]
0000170f	call	0	# fixup 00001710 REL32 GetWindowRect
00001714	test	eax, eax
00001716	je	58
00001718	xor	ecx, ecx
0000171a	mov	rdx, qword ptr [rip + 4197584]	# fixup 0000171d REL32 .bss
00001721	lea	r8, [rdi + 8]
00001725	mov	r9d, 2
0000172b	call	0	# fixup 0000172c REL32 MapWindowPoints
00001730	mov	eax, dword ptr [rdi + 8]
00001733	sub	dword ptr [rdi + 16], eax
00001736	mov	eax, dword ptr [rdi + 12]
00001739	sub	dword ptr [rdi + 20], eax
0000173c	add	rsi, 20
00001740	add	rdi, 24
00001744	dec	ebx
00001746	jne	-86
00001748	mov	dword ptr [rip + 11547012], 1	# fixup 0000174a REL32 .bss
00001752	add	rsp, 32
00001756	pop	rbx
00001757	pop	rdi
00001758	pop	rsi
00001759	ret
0000175a	cmp	dword ptr [rip + 11547015], 0	# fixup 0000175c REL32 .bss
00001761	{disp32} je	-568
00001767	mov	eax, dword ptr [rip + 11547008]	# fixup 00001769 REL32 .bss
0000176d	sub	eax, dword ptr [rip + 11547000]	# fixup 0000176f REL32 .bss
00001773	mov	dword ptr [r9 + 24], eax
00001777	mov	eax, dword ptr [rip + 11547012]	# fixup 00001779 REL32 .bss
0000177d	sub	eax, dword ptr [rip + 11547004]	# fixup 0000177f REL32 .bss
00001783	mov	dword ptr [r9 + 28], eax
00001787	{disp32} jmp	-601
0000178c	cmp	dword ptr [rip + 11547015], 0	# fixup 0000178e REL32 .bss
00001793	{disp32} je	-618
00001799	cmp	r8d, 1
0000179d	{disp32} je	-628
000017a3	movzx	eax, r9w
000017a7	sub	eax, dword ptr [rip + 11546992]	# fixup 000017a9 REL32 .bss
000017ad	{disp32} js	-644
000017b3	mov	dword ptr [rsp + 64], eax
000017b7	shr	r9d, 16
000017bb	sub	r9d, dword ptr [rip + 11546996]	# fixup 000017be REL32 .bss
000017c2	{disp32} js	-665
000017c8	mov	dword ptr [rsp + 68], r9d
000017cd	lea	rsi, [rip + 2836]	# fixup 000017d0 REL32 .rdata
000017d4	lea	rdi, [rip + 11546720]	# fixup 000017d7 REL32 .bss
000017db	mov	ebx, 11
000017e0	mov	rcx, qword ptr [rdi]
000017e3	mov	edx, dword ptr [rsp + 64]
000017e7	imul	edx, dword ptr [rsi + 4]
000017eb	add	edx, dword ptr [rdi + 8]
000017ee	mov	r8d, dword ptr [rsp + 68]
000017f3	imul	r8d, dword ptr [rsi + 8]
000017f8	add	r8d, dword ptr [rdi + 12]
000017fc	mov	r9d, dword ptr [rsp + 64]
00001801	imul	r9d, dword ptr [rsi + 12]
00001806	add	r9d, dword ptr [rdi + 16]
0000180a	mov	eax, dword ptr [rsp + 68]
0000180e	imul	eax, dword ptr [rsi + 16]
00001812	add	eax, dword ptr [rdi + 20]
00001815	mov	dword ptr [rsp + 32], eax
00001819	mov	qword ptr [rsp + 40], 1
00001822	call	0	# fixup 00001823 REL32 MoveWindow
00001827	add	rsi, 20
0000182b	add	rdi, 24
0000182f	dec	ebx
00001831	jne	-83
00001833	{disp32} jmp	-773
00001838	.nops 1
00001839	.nops 1
0000183a	.nops 1
0000183b	.nops 1
0000183c	.nops 1
0000183d	.nops 1
0000183e	.nops 1
0000183f	.nops 1
00001840	.nops 1
00001841	.nops 1
00001842	.nops 1
00001843	.nops 1
00001844	.endcode
00001844	.payload 00000004 00000bf0	# .rdata
00001844	.quads 0000000000000018 0000000000000000 0000000000000001 0000004c0055004e 004e0041004c0045 004d004f0048005f 0045004c00000045 0050005f004e0041 0000004800540041 006d006100780065 00730065006c0070 0041004c00450000 004f0054005f004e 00480043004c004f 0000004e00490041 004e0041004c0045
000018c4	.quads 005300490044005f 00520041005f0054 0056004900480043 00490044005f0045 b7afe80000000052 2e20a98be68980e9 6a626f2e8180e36f 69662e209688e620 a0e6203436646c65 20849ae78fbce5bc bbe48796e620732e e5afb7e88cbcefb6 ad9fe7809ce984be 20303632208ebae4 ace797ade5aab8e4 80b8e4008280e3a6
00001944	.quads 83e8aa8fe5a1ace6 e4a585e5968be6bd 8796e6aab8e480b8 e8008280e3b6bbe4 a98be68980e9b7af bcef8bbee4baa4e7 e486b0e59688e68c ae9be7aab8e480b8 bbe48796e687a0e6 e7a585e5968be6b6 8280e3a38fe597aa e4a4b8e48ebbe400 8bbee4baa4e7aab8 0a0d8ba7e580bce5 8980e9202e310a0d 646e695720a98be6
000019c4	.quads 209688e62073776f 9be72078756e694c e48796e687a0e6ae b982e78cbcefb6bb bce59c80e2bb87e5 e680a3e68ba7e580 8280e39d80e2a59f 8980e9202e320a0d ade59c80e2a98be6 e787b1e6b5aee697 a59fe69d80e296bc 87e9af8fe58b9ce7 e884bbe7b096e68d 8586e5849ae785a3 0a0d8280e3b9aee5 8be68980e9202e33
00001a44	.quads e5ba9ce69c80e2a9 8eb8e481a0e7a899 80e2a4bbe4878ce6 e6a785e7b9afe59d 878ce6a19de68faf 81e5849ae7a4bbe4 e58c92e5bba7e78f 8280e3828ae897ad e59fb9e40a0d0a0d 80bce59389e6af8f bfe4b1b7e5aa87e8 20849ae798ade59d 3436646c6569662e ef96bce787b1e620 b096e68d87e98cbc 9be79088e69f94e7
00001ac4	.quads e48796e687a0e6ae ade6008280e3b6bb e884a2e9a89ce5a3 96bce787b1e688a7 87e5b982e78280e3 e580bce59c80e2bb a59fe680a3e68ba7 87e9af8fe59d80e2 e69f94e7b096e68d 87a0e6ae9be79088 80e3b6bbe48796e6 bb87e5b982e70082 92e9898ce6bbb8e4 e59abce48e90e5ae ae9be7b096e6a89c bfe4adb8e495bde5
00001b44	.quads e49b9be598ade59d b6bbe48796e6bdbb 440a0d0a0d8280e3 626f2e7463657269 202020202020206a 2020202020202020 e5a585e593bee820 500a0dac9ce6af89 732e6d6172676f72 2020202020202020 2020202020202020 36646c6569662e20 b5aee697ade52034 0a0d96bce787b1e6 2e6d6172676f7250 202020202020206f
00001bc4	.quads 2020202020202020 b096e68d87e92020 9ae785a3e884bbe7 e687a0e6ae9be784 500a0db6bbe48796 642e6d6172676f72 78742e6d73617369 2020202020202074 e3bba7e78f81e520 a899e5ba9ce68180 8ce68eb8e481a0e7 0a0d0a0da4bbe487 b8e497bfe5a597e6 54414d20849ae7ad a4e7a8a1e8204843 e7aab8e4a4b8e4ba
00001c44	.quads 8796e687a0e6ae9b ade59080e9b6bbe4 e880b8e4828ae897 b7e5008280e3b487 e7a98be68980e9b2 8796e687a0e6ae9b 82e78280e3b6bbe4 e59c80e2bb87e5b9 80a3e68ba7e580bc bce49d80e2a59fe6 e6b9afe5b8a0e69a aab8e480b8e48faf 80e3828ae897ade5 95b3e6a097e60082 bee8968fe5bbafe8 e48796e6a585e593
00001cc4	.quads b7afe88280e3b6bb b7e8a59fe680a3e6 e68c92e584bee5af 8280e39099e9839d e68caee5b7afe800 8b8ee5a3a7e8b495 88e5a894e794bae5 e7ad9fe783bee8b0 b09ce5ac9ce6849a 80e384bee5afb7e8 95b3e6a097e60082 80e3a88ae5af90e5 e680a3e6b7afe882 84bee5afb7e8a59f 85e59986e58180e3 e59099e9839de6a5
00001d44	.quads 466e61654c208c92 70736e49646c6569 e36578652e746365 9ce5a3ade6008280 e3a59fe680a3e6a8 8690e784a4e58280 8fe5b497e99f9ce6 e7a59fe6a5bbe4af 97bfe5a597e68b9c e680a3e6008280e3 aa9ce69ab0e5a59f bcef9088e68caee5 e59088e68caee58c a5bbe4af8fe58e90 aae7ad97e9b385e5 008280e3a38fe597
00001dc4	.quads a4e5a59fe680a3e6 e88280e3a5b4e8b1 8b9ce7a59fe6b7af bcef97bfe5a597e6 e6a4aee8aea1e78c bca0e6b6bbe48796 89e68c92e58fbce5 e5a5b7e5809ce980 b7e5008280e3b785 e6ba87e585b6e8b2 9688e6b497e9b697 b8e497bfe5a597e6 e88280e39099e98a 8b9ce7a59fe6b7af 80e397bfe5a597e6 9f94e7b2b7e50082
00001e44	.quads a0e6ae9be79088e6 e5b6bbe48796e687 a899e5ba9ce68c92 8de585b8e681a0e7 e5af8fe58280e395 86a7e8a28de68788 89e69688e6be9be5 e593bee880bce593 95bde5ae9be7ba87 e6ae9be7008280e3 b6bbe48796e687a0 8ae897ade59080e9 e3b487e880b8e482 a98be68980e98280 aee697ade59c80e2 e296bce787b1e6b5
00001ec4	.quads 9c80e29688e69d80 a0e7a899e5ba9ce6 e4878ce68eb8e481 a59fe69d80e2a4bb 9ee693bbe78b9ce7 a097e6008280e39c 8fe5bbafe895b3e6 e68980e98089e696 8cbcefb6bbe48796 9fe680a3e6b7afe8 e7ba87e593bee8a5 8280e395bde5ae9b e9bbafe8aa8fe500 8280e388a7e884a2 bee8a89ce5af8fe5 e5ae9be7ba87e593
00001f44	.quads a68fe5adb8e495bd bbe48796e698ade5 aa8fe5008280e3b6 89e5baa4e7be98e6 e342694d2031208d 9389e6b7afe88280 87e593bee880bce5 e695bde5ae9be7ba 8caee58b9ce7a59f bbe48796e6b495e6 a597e6008280e3b6 95e983bee897bfe5 e597aae78cbcefbf be98e6aa8fe5a38f 90e5809ce6baa4e7 e342694d2031208e
00001fc4	.quads b3e6a097e6008280 e780bce59389e695 8280e395bde5ae9b b8e48980e9af8fe5 e8b996e68bb8e4ad b6b9e584bee5afb7 80e3b688e58da4e5 87a0e6ae9be70082 e220b6bbe48796e6 aee697ade5209286 2096bce787b1e6b5 e68d87e9209286e2 85a3e884bbe7b096 9080e9209286e220 a0e6828ae897ade5 9286e220b9afe5b8
00002044	.quads e7a899e5ba9ce620 878ce68eb8e481a0 6d61786500a4bbe4 6e69575c73656c70 65006f2e73776f64 5c73656c706d6178 006f2e78756e694c 2d656b6f6d732d2d 732d2d00656c6966 65004c00656b6f6d 730041006e006100 2800200020006d00 2c006f002e002a00 6f002e002a002000 20002c006a006200 290073002e002a00
000020c4	.quads 6f002e002a000000 6f002e002a003b00 2a003b006a006200 0000000073002e00 610065006c002e00 63002e0000006e00 000073002e000000 2e0000006f002e00 00006a0062006f00 0000000000000000
00002114	.fix64 00000000000008a1
0000211c	.fix64 00000000000008ad
00002124	.fix64 00000000000008b3
0000212c	.fix64 00000000000008b9
00002134	.fix64 00000000000008bf
0000213c	.asciz "LeanFieldInspect.exe --assemble-native-only "
00002169	.asciz "LeanFieldInspect.exe --inspect "
00002189	.quads 3436646c6569662e 2096bce787b1e620 e6ae9be7209286e2 b6bbe48796e687a0 ba9ce6209286e220 b8e481a0e7a899e5 00a4bbe4878ce68e 9688e62046464f43 9286e220464c4520 e6b5aee697ade520 86e22096bce787b1 b096e68d87e92092 e22085a3e884bbe7 ade59080e9209286 e5b8a0e6828ae897 e6209286e220b9af
00002209	.quads 81a0e7a899e5ba9c bbe4878ce68eb8e4 00000000000000a4 0000000000000000 0000000000000000 0000000000000000 0000000000000000 0000000000000000 0000000000000000 0000000000000000 0000000000000000 0000000000000000 0000000000000000 0000000000000000 0000000000000000 0000000000000000
00002289	.zero 00000013
0000229c	.fix64 00000000000008f8
000022a4	.fix64 0000000000000945
000022ac	.zero 00000030
000022dc	.fix64 0000000000000925
000022e4	.fix64 000000000000097d
000022ec	.ascii "0123456789ABCDEF"
000022fc	.quads 6d6172676f72505c 676f72505c00632e 505c00732e6d6172 642e6d6172676f72 78742e6d73617369 0000000000000074
0000232c	.fix64 0000000000000ab8
00002334	.fix64 0000000000000ac3
0000233c	.fix64 0000000000000ace
00002344	.quads 0073006e006f0043 00730061006c006f 0000007500000000 0000000000000001 0000000000000000 0000000000000065 0000000100000000 0000006600000000 0000000000000001 0000000000000000 0000000100000076 0000000000000000 0000007700000000 0000000000000000 0000000000000001 000000000000006b
000023c4	.zero 00000004
000023c8	.quads 0000000000000001 0000000100000071 0000000000000000 0000007200000000 0000000000000000 0000000100000001 0000000000000073 0000000100000001 0000007800000000 0000000100000000 0000000000000000 0000000000000074 0000000100000001
00002430	.zero 00000004
00002434	.reloc 00000001 00000022 00000087 REL32	# MultiByteToWideChar
0000243e	.reloc 00000001 00000035 00000088 REL32	# SetErrorMode
00002448	.reloc 00000001 0000003e 00000082 REL32	# .bss
00002452	.reloc 00000001 00000049 00000089 REL32	# GetModuleFileNameW
0000245c	.reloc 00000001 00000057 00000082 REL32	# .bss
00002466	.reloc 00000001 00000073 0000008a REL32	# SetCurrentDirectoryW
00002470	.reloc 00000001 0000007e 00000084 REL32	# .rdata
0000247a	.reloc 00000001 00000085 0000008b REL32	# SetEnvironmentVariableW
00002484	.reloc 00000001 0000008c 00000084 REL32	# .rdata
0000248e	.reloc 00000001 00000093 0000008b REL32	# SetEnvironmentVariableW
00002498	.reloc 00000001 0000009a 00000084 REL32	# .rdata
000024a2	.reloc 00000001 000000a1 0000008b REL32	# SetEnvironmentVariableW
000024ac	.reloc 00000001 000000a8 00000084 REL32	# .rdata
000024b6	.reloc 00000001 000000af 00000084 REL32	# .rdata
000024c0	.reloc 00000001 000000b4 0000008b REL32	# SetEnvironmentVariableW
000024ca	.reloc 00000001 000000c6 00000082 REL32	# .bss
000024d4	.reloc 00000001 000000df 00000082 REL32	# .bss
000024de	.reloc 00000001 000000e9 00000082 REL32	# .bss
000024e8	.reloc 00000001 000000f3 00000082 REL32	# .bss
000024f2	.reloc 00000001 000000fd 00000082 REL32	# .bss
000024fc	.reloc 00000001 00000105 00000082 REL32	# .bss
00002506	.reloc 00000001 0000011f 00000082 REL32	# .bss
00002510	.reloc 00000001 0000014d 00000082 REL32	# .bss
0000251a	.reloc 00000001 00000155 0000008c REL32	# GetFullPathNameW
00002524	.reloc 00000001 00000177 00000082 REL32	# .bss
0000252e	.reloc 00000001 0000017e 00000082 REL32	# .bss
00002538	.reloc 00000001 00000185 00000084 REL32	# .rdata
00002542	.reloc 00000001 0000018d 0000008d REL32	# CreatePipe
0000254c	.reloc 00000001 0000019c 00000082 REL32	# .bss
00002556	.reloc 00000001 000001a9 0000008e REL32	# SetHandleInformation
00002560	.reloc 00000001 000001c0 00000084 REL32	# .rdata
0000256a	.reloc 00000001 000001d2 00000084 REL32	# .rdata
00002574	.reloc 00000001 000001f2 0000008f REL32	# CreateFileW
0000257e	.reloc 00000001 00000203 00000082 REL32	# .bss
00002588	.reloc 00000001 00000209 00000082 REL32	# .bss
00002592	.reloc 00000001 00000213 00000082 REL32	# .bss
0000259c	.reloc 00000001 0000021e 00000082 REL32	# .bss
000025a6	.reloc 00000001 00000225 00000082 REL32	# .bss
000025b0	.reloc 00000001 0000022c 00000082 REL32	# .bss
000025ba	.reloc 00000001 00000233 00000082 REL32	# .bss
000025c4	.reloc 00000001 0000023a 00000082 REL32	# .bss
000025ce	.reloc 00000001 00000241 00000082 REL32	# .bss
000025d8	.reloc 00000001 00000272 00000082 REL32	# .bss
000025e2	.reloc 00000001 0000027e 00000082 REL32	# .bss
000025ec	.reloc 00000001 00000288 00000090 REL32	# CreateProcessW
000025f6	.reloc 00000001 00000293 00000091 REL32	# GetLastError
00002600	.reloc 00000001 00000299 00000082 REL32	# .bss
0000260a	.reloc 00000001 000002a5 00000082 REL32	# .bss
00002614	.reloc 00000001 000002aa 00000092 REL32	# CloseHandle
0000261e	.reloc 00000001 000002b1 00000082 REL32	# .bss
00002628	.reloc 00000001 000002b6 00000092 REL32	# CloseHandle
00002632	.reloc 00000001 000002c5 00000082 REL32	# .bss
0000263c	.reloc 00000001 000002ca 00000092 REL32	# CloseHandle
00002646	.reloc 00000001 000002cf 00000093 REL32	# GetTickCount
00002650	.reloc 00000001 000002d5 00000082 REL32	# .bss
0000265a	.reloc 00000001 000002e0 00000093 REL32	# GetTickCount
00002664	.reloc 00000001 000002e6 00000082 REL32	# .bss
0000266e	.reloc 00000001 000002f4 00000082 REL32	# .bss
00002678	.reloc 00000001 000002fb 00000094 REL32	# WaitForSingleObject
00002682	.reloc 00000001 00000317 00000082 REL32	# .bss
0000268c	.reloc 00000001 00000326 00000082 REL32	# .bss
00002696	.reloc 00000001 00000339 00000095 REL32	# PeekNamedPipe
000026a0	.reloc 00000001 00000344 00000082 REL32	# .bss
000026aa	.reloc 00000001 0000034f 00000082 REL32	# .bss
000026b4	.reloc 00000001 00000366 00000082 REL32	# .bss
000026be	.reloc 00000001 00000370 00000082 REL32	# .bss
000026c8	.reloc 00000001 00000377 00000082 REL32	# .bss
000026d2	.reloc 00000001 00000385 00000096 REL32	# ReadFile
000026dc	.reloc 00000001 0000038f 00000082 REL32	# .bss
000026e6	.reloc 00000001 00000395 00000082 REL32	# .bss
000026f0	.reloc 00000001 0000039f 00000091 REL32	# GetLastError
000026fa	.reloc 00000001 000003af 00000082 REL32	# .bss
00002704	.reloc 00000001 000003b9 00000094 REL32	# WaitForSingleObject
0000270e	.reloc 00000001 000003d6 00000082 REL32	# .bss
00002718	.reloc 00000001 000003dd 00000082 REL32	# .bss
00002722	.reloc 00000001 000003e2 00000097 REL32	# GetExitCodeProcess
0000272c	.reloc 00000001 000003eb 00000091 REL32	# GetLastError
00002736	.reloc 00000001 000003ff 00000082 REL32	# .bss
00002740	.reloc 00000001 00000406 00000082 REL32	# .bss
0000274a	.reloc 00000001 00000410 00000098 REL32	# TerminateProcess
00002754	.reloc 00000001 00000417 00000082 REL32	# .bss
0000275e	.reloc 00000001 00000421 00000094 REL32	# WaitForSingleObject
00002768	.reloc 00000001 00000428 00000082 REL32	# .bss
00002772	.reloc 00000001 0000042d 00000092 REL32	# CloseHandle
0000277c	.reloc 00000001 00000434 00000091 REL32	# GetLastError
00002786	.reloc 00000001 0000043a 00000082 REL32	# .bss
00002790	.reloc 00000001 00000441 00000082 REL32	# .bss
0000279a	.reloc 00000001 00000446 00000092 REL32	# CloseHandle
000027a4	.reloc 00000001 0000044d 00000082 REL32	# .bss
000027ae	.reloc 00000001 00000452 00000092 REL32	# CloseHandle
000027b8	.reloc 00000001 00000458 00000082 REL32	# .bss
000027c2	.reloc 00000001 0000045f 00000082 REL32	# .bss
000027cc	.reloc 00000001 00000471 00000091 REL32	# GetLastError
000027d6	.reloc 00000001 00000477 00000082 REL32	# .bss
000027e0	.reloc 00000001 0000047d 00000082 REL32	# .bss
000027ea	.reloc 00000001 00000497 00000082 REL32	# .bss
000027f4	.reloc 00000001 000004a9 00000082 REL32	# .bss
000027fe	.reloc 00000001 000004b4 00000082 REL32	# .bss
00002808	.reloc 00000001 000004b9 00000099 REL32	# SetDlgItemTextW
00002812	.reloc 00000001 000004ce 00000082 REL32	# .bss
0000281c	.reloc 00000001 000004d3 0000009a REL32	# GetDlgItem
00002826	.reloc 00000001 000004df 0000009b REL32	# EnableWindow
00002830	.reloc 00000001 00000503 0000008c REL32	# GetFullPathNameW
0000283a	.reloc 00000001 00000541 00000082 REL32	# .bss
00002844	.reloc 00000001 00000555 00000082 REL32	# .bss
0000284e	.reloc 00000001 0000057f 00000084 REL32	# .rdata
00002858	.reloc 00000001 0000058b 0000009c REL32	# lstrcmpiW
00002862	.reloc 00000001 000005a3 0000009d REL32	# GetFileAttributesW
0000286c	.reloc 00000001 000005c5 00000082 REL32	# .bss
00002876	.reloc 00000001 000005cc 00000082 REL32	# .bss
00002880	.reloc 00000001 000005db 00000082 REL32	# .bss
0000288a	.reloc 00000001 000005e7 00000082 REL32	# .bss
00002894	.reloc 00000001 000005ec 00000099 REL32	# SetDlgItemTextW
0000289e	.reloc 00000001 00000613 00000084 REL32	# .rdata
000028a8	.reloc 00000001 00000624 00000084 REL32	# .rdata
000028b2	.reloc 00000001 0000063c 00000084 REL32	# .rdata
000028bc	.reloc 00000001 00000656 00000082 REL32	# .bss
000028c6	.reloc 00000001 00000668 00000082 REL32	# .bss
000028d0	.reloc 00000001 0000067e 00000082 REL32	# .bss
000028da	.reloc 00000001 0000068f 00000082 REL32	# .bss
000028e4	.reloc 00000001 0000069c 00000082 REL32	# .bss
000028ee	.reloc 00000001 000006a7 00000084 REL32	# .rdata
000028f8	.reloc 00000001 000006b9 00000082 REL32	# .bss
00002902	.reloc 00000001 000006d5 0000009e REL32	# GetOpenFileNameW
0000290c	.reloc 00000001 000006e0 00000082 REL32	# .bss
00002916	.reloc 00000001 000006f5 00000082 REL32	# .bss
00002920	.reloc 00000001 00000708 00000082 REL32	# .bss
0000292a	.reloc 00000001 00000712 00000084 REL32	# .rdata
00002934	.reloc 00000001 00000762 00000082 REL32	# .bss
0000293e	.reloc 00000001 000007c8 00000084 REL32	# .rdata
00002948	.reloc 00000001 000007d9 00000084 REL32	# .rdata
00002952	.reloc 00000001 000007ea 00000084 REL32	# .rdata
0000295c	.reloc 00000001 00000810 00000082 REL32	# .bss
00002966	.reloc 00000001 0000081e 00000082 REL32	# .bss
00002970	.reloc 00000001 00000835 0000009f REL32	# GetCurrentProcessId
0000297a	.reloc 00000001 00000845 00000093 REL32	# GetTickCount
00002984	.reloc 00000001 00000856 00000082 REL32	# .bss
0000298e	.reloc 00000001 0000085c 00000082 REL32	# .bss
00002998	.reloc 00000001 0000086c 00000082 REL32	# .bss
000029a2	.reloc 00000001 00000873 00000082 REL32	# .bss
000029ac	.reloc 00000001 00000883 00000082 REL32	# .bss
000029b6	.reloc 00000001 00000888 000000a0 REL32	# lstrlenW
000029c0	.reloc 00000001 00000896 00000082 REL32	# .bss
000029ca	.reloc 00000001 0000089b 0000009d REL32	# GetFileAttributesW
000029d4	.reloc 00000001 000008ee 000000a1 REL32	# WideCharToMultiByte
000029de	.reloc 00000001 00000911 00000082 REL32	# .bss
000029e8	.reloc 00000001 0000091e 00000082 REL32	# .bss
000029f2	.reloc 00000001 0000092c 00000082 REL32	# .bss
000029fc	.reloc 00000001 00000931 0000008a REL32	# SetCurrentDirectoryW
00002a06	.reloc 00000001 00000956 00000082 REL32	# .bss
00002a10	.reloc 00000001 0000095c 00000082 REL32	# .bss
00002a1a	.reloc 00000001 00000966 00000084 REL32	# .rdata
00002a24	.reloc 00000001 00000971 00000082 REL32	# .bss
00002a2e	.reloc 00000001 00000980 00000082 REL32	# .bss
00002a38	.reloc 00000001 00000997 00000082 REL32	# .bss
00002a42	.reloc 00000001 000009ae 00000082 REL32	# .bss
00002a4c	.reloc 00000001 000009ba 00000082 REL32	# .bss
00002a56	.reloc 00000001 000009bf 00000099 REL32	# SetDlgItemTextW
00002a60	.reloc 00000001 000009c5 00000082 REL32	# .bss
00002a6a	.reloc 00000001 000009cf 00000082 REL32	# .bss
00002a74	.reloc 00000001 000009da 00000082 REL32	# .bss
00002a7e	.reloc 00000001 000009ed 000000a2 REL32	# SetTimer
00002a88	.reloc 00000001 00000a1b 000000a3 REL32	# CreateThread
00002a92	.reloc 00000001 00000a27 00000082 REL32	# .bss
00002a9c	.reloc 00000001 00000a73 00000084 REL32	# .rdata
00002aa6	.reloc 00000001 00000a81 00000082 REL32	# .bss
00002ab0	.reloc 00000001 00000a8b 000000a4 REL32	# KillTimer
00002aba	.reloc 00000001 00000a97 00000084 REL32	# .rdata
00002ac4	.reloc 00000001 00000aa2 00000082 REL32	# .bss
00002ace	.reloc 00000001 00000aaf 000000a5 REL32	# PostQuitMessage
00002ad8	.reloc 00000001 00000abd 00000082 REL32	# .bss
00002ae2	.reloc 00000001 00000acf 00000082 REL32	# .bss
00002aec	.reloc 00000001 00000adf 00000094 REL32	# WaitForSingleObject
00002af6	.reloc 00000001 00000aec 00000082 REL32	# .bss
00002b00	.reloc 00000001 00000af2 00000082 REL32	# .bss
00002b0a	.reloc 00000001 00000afe 00000082 REL32	# .bss
00002b14	.reloc 00000001 00000b17 00000082 REL32	# .bss
00002b1e	.reloc 00000001 00000b21 000000a4 REL32	# KillTimer
00002b28	.reloc 00000001 00000b28 00000082 REL32	# .bss
00002b32	.reloc 00000001 00000b2d 00000092 REL32	# CloseHandle
00002b3c	.reloc 00000001 00000b34 00000082 REL32	# .bss
00002b46	.reloc 00000001 00000b62 00000082 REL32	# .bss
00002b50	.reloc 00000001 00000b6f 00000082 REL32	# .bss
00002b5a	.reloc 00000001 00000b84 00000082 REL32	# .bss
00002b64	.reloc 00000001 00000b9e 00000082 REL32	# .bss
00002b6e	.reloc 00000001 00000ba8 00000082 REL32	# .bss
00002b78	.reloc 00000001 00000bb2 0000009a REL32	# GetDlgItem
00002b82	.reloc 00000001 00000bba 000000a6 REL32	# GetWindowTextLengthW
00002b8c	.reloc 00000001 00000bd7 000000a5 REL32	# PostQuitMessage
00002b96	.reloc 00000001 00000be6 00000082 REL32	# .bss
00002ba0	.reloc 00000001 00000bf1 00000082 REL32	# .bss
00002baa	.reloc 00000001 00000c09 00000084 REL32	# .rdata
00002bb4	.reloc 00000001 00000c1c 00000084 REL32	# .rdata
00002bbe	.reloc 00000001 00000c33 00000084 REL32	# .rdata
00002bc8	.reloc 00000001 00000c40 00000082 REL32	# .bss
00002bd2	.reloc 00000001 00000c4f 00000084 REL32	# .rdata
00002bdc	.reloc 00000001 00000c62 00000084 REL32	# .rdata
00002be6	.reloc 00000001 00000c82 00000082 REL32	# .bss
00002bf0	.reloc 00000001 00000c89 00000082 REL32	# .bss
00002bfa	.reloc 00000001 00000c8e 000000a7 REL32	# lstrcpyW
00002c04	.reloc 00000001 00000c95 00000082 REL32	# .bss
00002c0e	.reloc 00000001 00000c9a 000000a0 REL32	# lstrlenW
00002c18	.reloc 00000001 00000ca1 00000082 REL32	# .bss
00002c22	.reloc 00000001 00000cac 00000084 REL32	# .rdata
00002c2c	.reloc 00000001 00000cc6 00000082 REL32	# .bss
00002c36	.reloc 00000001 00000ccb 0000009d REL32	# GetFileAttributesW
00002c40	.reloc 00000001 00000cf2 00000082 REL32	# .bss
00002c4a	.reloc 00000001 00000cf7 0000009d REL32	# GetFileAttributesW
00002c54	.reloc 00000001 00000d43 00000082 REL32	# .bss
00002c5e	.reloc 00000001 00000d4f 00000082 REL32	# .bss
00002c68	.reloc 00000001 00000d69 00000087 REL32	# MultiByteToWideChar
00002c72	.reloc 00000001 00000da4 00000082 REL32	# .bss
00002c7c	.reloc 00000001 00000db0 00000082 REL32	# .bss
00002c86	.reloc 00000001 00000db5 00000099 REL32	# SetDlgItemTextW
00002c90	.reloc 00000001 00000dc7 00000082 REL32	# .bss
00002c9a	.reloc 00000001 00000dce 00000082 REL32	# .bss
00002ca4	.reloc 00000001 00000df1 00000082 REL32	# .bss
00002cae	.reloc 00000001 00000e10 000000a8 REL32	# SendDlgItemMessageW
00002cb8	.reloc 00000001 00000e17 00000082 REL32	# .bss
00002cc2	.reloc 00000001 00000e33 000000a8 REL32	# SendDlgItemMessageW
00002ccc	.reloc 00000001 00000e4c 00000082 REL32	# .bss
00002cd6	.reloc 00000001 00000e53 00000082 REL32	# .bss
00002ce0	.reloc 00000001 00000e58 000000a7 REL32	# lstrcpyW
00002cea	.reloc 00000001 00000e7a 00000082 REL32	# .bss
00002cf4	.reloc 00000001 00000e85 00000082 REL32	# .bss
00002cfe	.reloc 00000001 00000eb3 0000008f REL32	# CreateFileW
00002d08	.reloc 00000001 00000eca 00000082 REL32	# .bss
00002d12	.reloc 00000001 00000ed7 00000082 REL32	# .bss
00002d1c	.reloc 00000001 00000ee5 00000096 REL32	# ReadFile
00002d26	.reloc 00000001 00000eef 00000092 REL32	# CloseHandle
00002d30	.reloc 00000001 00000efa 00000082 REL32	# .bss
00002d3a	.reloc 00000001 00000f10 00000082 REL32	# .bss
00002d44	.reloc 00000001 00000f1b 00000082 REL32	# .bss
00002d4e	.reloc 00000001 00000f34 00000084 REL32	# .rdata
00002d58	.reloc 00000001 00000f47 00000084 REL32	# .rdata
00002d62	.reloc 00000001 00000f5a 00000084 REL32	# .rdata
00002d6c	.reloc 00000001 00000f67 00000082 REL32	# .bss
00002d76	.reloc 00000001 00000f77 00000084 REL32	# .rdata
00002d80	.reloc 00000001 00000f8f 00000084 REL32	# .rdata
00002d8a	.reloc 00000001 00000fa2 00000084 REL32	# .rdata
00002d94	.reloc 00000001 00000fb8 00000082 REL32	# .bss
00002d9e	.reloc 00000001 00000fbd 0000009d REL32	# GetFileAttributesW
00002da8	.reloc 00000001 00000fd0 00000082 REL32	# .bss
00002db2	.reloc 00000001 00000fd9 00000082 REL32	# .bss
00002dbc	.reloc 00000001 00000ff3 000000a9 REL32	# ShellExecuteW
00002dc6	.reloc 00000001 00001005 00000084 REL32	# .rdata
00002dd0	.reloc 00000001 00001034 00000082 REL32	# .bss
00002dda	.reloc 00000001 0000103d 000000aa REL32	# GetCommandLineW
00002de4	.reloc 00000001 00001047 00000082 REL32	# .bss
00002dee	.reloc 00000001 0000104c 000000ab REL32	# CommandLineToArgvW
00002df8	.reloc 00000001 0000105f 00000082 REL32	# .bss
00002e02	.reloc 00000001 00001065 00000082 REL32	# .bss
00002e0c	.reloc 00000001 00001087 00000084 REL32	# .rdata
00002e16	.reloc 00000001 00001098 00000082 REL32	# .bss
00002e20	.reloc 00000001 000010a7 00000082 REL32	# .bss
00002e2a	.reloc 00000001 000010c6 00000084 REL32	# .rdata
00002e34	.reloc 00000001 000010d7 00000082 REL32	# .bss
00002e3e	.reloc 00000001 000010e6 00000082 REL32	# .bss
00002e48	.reloc 00000001 00001109 00000082 REL32	# .bss
00002e52	.reloc 00000001 0000111c 00000082 REL32	# .bss
00002e5c	.reloc 00000001 00001127 00000082 REL32	# .bss
00002e66	.reloc 00000001 0000112c 000000c4 REL32	# LocalFree
00002e70	.reloc 00000001 00001140 000000ac REL32	# GetModuleHandleW
00002e7a	.reloc 00000001 00001160 000000ad REL32	# CreateDialogParamW
00002e84	.reloc 00000001 0000116f 00000082 REL32	# .bss
00002e8e	.reloc 00000001 00001178 00000082 REL32	# .bss
00002e98	.reloc 00000001 0000118d 00000082 REL32	# .bss
00002ea2	.reloc 00000001 00001197 000000ae REL32	# ShowWindow
00002eac	.reloc 00000001 0000119e 00000082 REL32	# .bss
00002eb6	.reloc 00000001 000011a3 000000af REL32	# UpdateWindow
00002ec0	.reloc 00000001 000011aa 00000082 REL32	# .bss
00002eca	.reloc 00000001 000011b7 000000b0 REL32	# GetMessageW
00002ed4	.reloc 00000001 000011c8 00000082 REL32	# .bss
00002ede	.reloc 00000001 000011cf 00000082 REL32	# .bss
00002ee8	.reloc 00000001 000011d4 000000b1 REL32	# IsDialogMessageW
00002ef2	.reloc 00000001 000011df 00000082 REL32	# .bss
00002efc	.reloc 00000001 000011e4 000000b2 REL32	# TranslateMessage
00002f06	.reloc 00000001 000011eb 00000082 REL32	# .bss
00002f10	.reloc 00000001 000011f0 000000b3 REL32	# DispatchMessageW
00002f1a	.reloc 00000001 000011f8 00000082 REL32	# .bss
00002f24	.reloc 00000001 000011ff 00000082 REL32	# .bss
00002f2e	.reloc 00000001 00001204 000000b4 REL32	# DestroyWindow
00002f38	.reloc 00000001 0000120b 00000082 REL32	# .bss
00002f42	.reloc 00000001 00001215 000000b5 REL32	# DeleteObject
00002f4c	.reloc 00000001 0000121c 000000b6 REL32	# ExitProcess
00002f56	.reloc 00000001 00001222 00000082 REL32	# .bss
00002f60	.reloc 00000001 0000122c 00000084 REL32	# .rdata
00002f6a	.reloc 00000001 00001233 00000082 REL32	# .bss
00002f74	.reloc 00000001 00001247 00000082 REL32	# .bss
00002f7e	.reloc 00000001 00001255 000000b7 REL32	# MessageBoxW
00002f88	.reloc 00000001 0000125f 000000b6 REL32	# ExitProcess
00002f92	.reloc 00000001 000012c5 00000082 REL32	# .bss
00002f9c	.reloc 00000001 0000133b 00000082 REL32	# .bss
00002fa6	.reloc 00000001 00001351 00000084 REL32	# .rdata
00002fb0	.reloc 00000001 0000136c 00000084 REL32	# .rdata
00002fba	.reloc 00000001 00001382 00000084 REL32	# .rdata
00002fc4	.reloc 00000001 000013be 00000082 REL32	# .bss
00002fce	.reloc 00000001 000013d8 000000b8 REL32	# DragQueryFileW
00002fd8	.reloc 00000001 000013ed 000000b8 REL32	# DragQueryFileW
00002fe2	.reloc 00000001 00001406 00000082 REL32	# .bss
00002fec	.reloc 00000001 00001411 000000b8 REL32	# DragQueryFileW
00002ff6	.reloc 00000001 0000141c 00000082 REL32	# .bss
00003000	.reloc 00000001 0000142f 00000084 REL32	# .rdata
0000300a	.reloc 00000001 00001442 00000084 REL32	# .rdata
00003014	.reloc 00000001 0000144f 000000b9 REL32	# DragFinish
0000301e	.reloc 00000001 00001458 00000082 REL32	# .bss
00003028	.reloc 00000001 00001462 000000a5 REL32	# PostQuitMessage
00003032	.reloc 00000001 00001470 00000084 REL32	# .rdata
0000303c	.reloc 00000001 0000148f 00000082 REL32	# .bss
00003046	.reloc 00000001 000014a1 000000ba REL32	# DragAcceptFiles
00003050	.reloc 00000001 000014a9 000000bb REL32	# GetDC
0000305a	.reloc 00000001 000014b9 000000bc REL32	# GetDeviceCaps
00003064	.reloc 00000001 000014c6 000000bd REL32	# ReleaseDC
0000306e	.reloc 00000001 000014d8 000000be REL32	# MulDiv
00003078	.reloc 00000001 0000153a 00000084 REL32	# .rdata
00003082	.reloc 00000001 00001544 000000bf REL32	# CreateFontW
0000308c	.reloc 00000001 0000154b 00000082 REL32	# .bss
00003096	.reloc 00000001 0000156f 000000a8 REL32	# SendDlgItemMessageW
000030a0	.reloc 00000001 00001591 000000a8 REL32	# SendDlgItemMessageW
000030aa	.reloc 00000001 000015a1 00000082 REL32	# .bss
000030b4	.reloc 00000001 000015aa 00000082 REL32	# .bss
000030be	.reloc 00000001 000015bd 00000084 REL32	# .rdata
000030c8	.reloc 00000001 000015ce 00000084 REL32	# .rdata
000030d2	.reloc 00000001 000015df 00000084 REL32	# .rdata
000030dc	.reloc 00000001 000015f0 00000082 REL32	# .bss
000030e6	.reloc 00000001 00001608 00000082 REL32	# .bss
000030f0	.reloc 00000001 0000160f 00000082 REL32	# .bss
000030fa	.reloc 00000001 00001614 000000c0 REL32	# GetWindowRect
00003104	.reloc 00000001 0000161b 00000082 REL32	# .bss
0000310e	.reloc 00000001 00001622 00000082 REL32	# .bss
00003118	.reloc 00000001 00001627 000000c1 REL32	# GetClientRect
00003122	.reloc 00000001 0000162e 00000084 REL32	# .rdata
0000312c	.reloc 00000001 00001635 00000082 REL32	# .bss
00003136	.reloc 00000001 00001641 00000082 REL32	# .bss
00003140	.reloc 00000001 00001648 0000009a REL32	# GetDlgItem
0000314a	.reloc 00000001 0000165c 000000c0 REL32	# GetWindowRect
00003154	.reloc 00000001 00001669 00000082 REL32	# .bss
0000315e	.reloc 00000001 00001678 000000c2 REL32	# MapWindowPoints
00003168	.reloc 00000001 00001696 00000082 REL32	# .bss
00003172	.reloc 00000001 000016a8 00000082 REL32	# .bss
0000317c	.reloc 00000001 000016b5 00000082 REL32	# .bss
00003186	.reloc 00000001 000016bb 00000082 REL32	# .bss
00003190	.reloc 00000001 000016c5 00000082 REL32	# .bss
0000319a	.reloc 00000001 000016cb 00000082 REL32	# .bss
000031a4	.reloc 00000001 000016da 00000082 REL32	# .bss
000031ae	.reloc 00000001 000016f5 00000082 REL32	# .bss
000031b8	.reloc 00000001 0000170a 00000082 REL32	# .bss
000031c2	.reloc 00000001 0000171c 00000084 REL32	# .rdata
000031cc	.reloc 00000001 00001723 00000082 REL32	# .bss
000031d6	.reloc 00000001 0000176f 000000c3 REL32	# MoveWindow
000031e0	.reloc 00000004 000008d0 00000084 ADDR64	# .rdata
000031ea	.reloc 00000004 000008d8 00000084 ADDR64	# .rdata
000031f4	.reloc 00000004 000008e0 00000084 ADDR64	# .rdata
000031fe	.reloc 00000004 000008e8 00000084 ADDR64	# .rdata
00003208	.reloc 00000004 000008f0 00000084 ADDR64	# .rdata
00003212	.reloc 00000004 00000a58 00000084 ADDR64	# .rdata
0000321c	.reloc 00000004 00000a60 00000084 ADDR64	# .rdata
00003226	.reloc 00000004 00000a98 00000084 ADDR64	# .rdata
00003230	.reloc 00000004 00000aa0 00000084 ADDR64	# .rdata
0000323a	.reloc 00000004 00000ae8 00000084 ADDR64	# .rdata
00003244	.reloc 00000004 00000af0 00000084 ADDR64	# .rdata
0000324e	.reloc 00000004 00000af8 00000084 ADDR64	# .rdata
00003258	.coffsym 00000000 fffe FILE NONE 00000000 01 =.file
0000326a	.auxfile1 00000001 =fake
0000327c	.coffsym 00000002 ffff STATIC NONE 00000001 00 @00000004	# OBJECT_DESK
0000328e	.coffsym 00000003 ffff STATIC NONE 00000001 00 @00000010	# GUI_DRIVER
000032a0	.coffsym 00000004 ffff STATIC NONE 00000001 00 @0000001b	# FIELD_DRIVER
000032b2	.coffsym 00000005 ffff STATIC NONE 005265c0 00 @00000028	# WA_TIMEOUT_MS
000032c4	.coffsym 00000006 ffff STATIC NONE 00400000 00 =WA_CAP
000032d6	.coffsym 00000007 0003 STATIC NONE 00000000 00 @00000036	# wa_buffer
000032e8	.coffsym 00000008 0003 STATIC NONE 00400008 00 @00000040	# wa_length
000032fa	.coffsym 00000009 0003 STATIC NONE 0040000c 00 =wa_error
0000330c	.coffsym 0000000a 0003 STATIC NONE 00400010 00 =wa_code
0000331e	.coffsym 0000000b 0003 STATIC NONE 00400014 00 =wa_app
00003330	.coffsym 0000000c 0003 STATIC NONE 0040021c 00 =wa_path
00003342	.coffsym 0000000d 0003 STATIC NONE 00400424 00 =wa_cmd
00003354	.coffsym 0000000e 0003 STATIC NONE 00400c24 00 =wa_stdin
00003366	.coffsym 0000000f 0003 STATIC NONE 00400c2c 00 @0000004a	# wa_reader
00003378	.coffsym 00000010 0003 STATIC NONE 00400c34 00 @00000054	# wa_writer
0000338a	.coffsym 00000011 0003 STATIC NONE 00400c3c 00 =wa_info
0000339c	.coffsym 00000012 0003 STATIC NONE 00400ca4 00 @0000005e	# wa_process
000033ae	.coffsym 00000013 0003 STATIC NONE 00400cbc 00 =wa_count
000033c0	.coffsym 00000014 0003 STATIC NONE 00400cc0 00 =wa_start
000033d2	.coffsym 00000015 0004 STATIC NONE 00000000 00 @00000069	# wa_inherit
000033e4	.coffsym 00000016 0004 STATIC NONE 00000018 00 =wa_nul
000033f6	.coffsym 00000017 0004 STATIC NONE 00000020 00 =wa_elan
00003408	.coffsym 00000018 0004 STATIC NONE 00000034 00 @00000074	# wa_lean_path
0000341a	.coffsym 00000019 0004 STATIC NONE 00000048 00 @00000081	# wa_examples
0000342c	.coffsym 0000001a 0004 STATIC NONE 0000005a 00 =wa_tool
0000343e	.coffsym 0000001b 0004 STATIC NONE 00000078 00 =wa_dist
00003450	.coffsym 0000001c 0001 LABEL NONE 00000000 00 =wa_wide
00003462	.coffsym 0000001d 0001 LABEL NONE 0000002b 00 =wa_setup
00003474	.coffsym 0000001e 0001 LABEL NONE 000000d3 00 =wa_run
00003486	.coffsym 0000001f ffff STATIC NONE 00100000 00 @0000008d	# ST_VIEW_LIMIT
00003498	.coffsym 00000020 ffff STATIC NONE 00000065 00 =ST_INPUT
000034aa	.coffsym 00000021 ffff STATIC NONE 00000066 00 =ST_PICK
000034bc	.coffsym 00000022 ffff STATIC NONE 00000067 00 @0000009b	# ST_SAMPLE
000034ce	.coffsym 00000023 ffff STATIC NONE 00000068 00 @000000a5	# ST_THEORY
000034e0	.coffsym 00000024 ffff STATIC NONE 00000069 00 @000000af	# ST_NATIVE
000034f2	.coffsym 00000025 ffff STATIC NONE 0000006a 00 =ST_LINK
00003504	.coffsym 00000026 ffff STATIC NONE 0000006b 00 =ST_ROUTE
00003516	.coffsym 00000027 ffff STATIC NONE 0000006c 00 =ST_BUILD
00003528	.coffsym 00000028 ffff STATIC NONE 0000006d 00 =ST_LOG
0000353a	.coffsym 00000029 ffff STATIC NONE 0000006e 00 =ST_C
0000354c	.coffsym 0000002a ffff STATIC NONE 0000006f 00 =ST_S
0000355e	.coffsym 0000002b ffff STATIC NONE 00000070 00 =ST_LIST
00003570	.coffsym 0000002c ffff STATIC NONE 00000071 00 @000000b9	# ST_BROWSE
00003582	.coffsym 0000002d ffff STATIC NONE 00000072 00 =ST_TEXT
00003594	.coffsym 0000002e ffff STATIC NONE 00000073 00 =ST_NOTE
000035a6	.coffsym 0000002f ffff STATIC NONE 00000074 00 @000000c3	# ST_OUTPUT
000035b8	.coffsym 00000030 ffff STATIC NONE 00000021 00 =ST_TIMER
000035ca	.coffsym 00000031 0003 STATIC NONE 00400cd0 00 =st_hwnd
000035dc	.coffsym 00000032 0003 STATIC NONE 00400cd8 00 @000000cd	# st_worker
000035ee	.coffsym 00000033 0003 STATIC NONE 00400ce0 00 =st_args
00003600	.coffsym 00000034 0003 STATIC NONE 00400ce8 00 =st_msg
00003612	.coffsym 00000035 0003 STATIC NONE 00400d18 00 =st_open
00003624	.coffsym 00000036 0003 STATIC NONE 00400db0 00 =st_src
00003636	.coffsym 00000037 0003 STATIC NONE 00400fb8 00 =st_dest
00003648	.coffsym 00000038 0003 STATIC NONE 004011c0 00 @000000d7	# st_candidate
0000365a	.coffsym 00000039 0003 STATIC NONE 004013c8 00 @000000e4	# st_absolute
0000366c	.coffsym 0000003a 0003 STATIC NONE 004015d0 00 =st_item
0000367e	.coffsym 0000003b 0003 STATIC NONE 00401810 00 =st_u16
00003690	.coffsym 0000003c 0003 STATIC NONE 00402010 00 =st_cmd
000036a2	.coffsym 0000003d 0003 STATIC NONE 00403010 00 =st_argc
000036b4	.coffsym 0000003e 0003 STATIC NONE 00403014 00 @000000f0	# st_hidden
000036c6	.coffsym 0000003f 0003 STATIC NONE 00403018 00 =st_kind
000036d8	.coffsym 00000040 0003 STATIC NONE 0040301c 00 =st_mode
000036ea	.coffsym 00000041 0003 STATIC NONE 00403020 00 =st_seq
000036fc	.coffsym 00000042 0003 STATIC NONE 00403024 00 =st_last
0000370e	.coffsym 00000043 0003 STATIC NONE 00403028 00 =st_built
00003720	.coffsym 00000044 0003 STATIC NONE 0040302c 00 @000000fa	# st_test_mode
00003732	.coffsym 00000045 0003 STATIC NONE 00403030 00 @00000107	# st_preselect
00003744	.coffsym 00000046 0003 STATIC NONE 00403034 00 =st_count
00003756	.coffsym 00000047 0003 STATIC NONE 00403038 00 @00000114	# st_filedata
00003768	.coffsym 00000048 0003 STATIC NONE 0050303c 00 @00000120	# st_display
0000377a	.coffsym 00000049 0004 STATIC NONE 000000a4 00 =st_empty
0000378c	.coffsym 0000004a 0004 STATIC NONE 000000a5 00 @0000012b	# st_invalid
0000379e	.coffsym 0000004b 0004 STATIC NONE 000000fd 00 @00000136	# st_multiple
000037b0	.coffsym 0000004c 0004 STATIC NONE 0000011f 00 @00000142	# st_initial
000037c2	.coffsym 0000004d 0004 STATIC NONE 00000159 00 =st_intro
000037d4	.coffsym 0000004e 0004 STATIC NONE 0000028e 00 @0000014d	# st_selected
000037e6	.coffsym 0000004f 0004 STATIC NONE 000002da 00 @00000159	# st_object_info
000037f8	.coffsym 00000050 0004 STATIC NONE 0000041e 00 @00000168	# st_object_note
0000380a	.coffsym 00000051 0004 STATIC NONE 0000046a 00 @00000177	# st_input_bad
0000381c	.coffsym 00000052 0004 STATIC NONE 000004a1 00 @00000184	# st_setup_bad
0000382e	.coffsym 00000053 0004 STATIC NONE 000004d2 00 @00000191	# st_start_bad
00003840	.coffsym 00000054 0004 STATIC NONE 0000051b 00 @0000019e	# st_inflight
00003852	.coffsym 00000055 0004 STATIC NONE 0000054c 00 =st_busy
00003864	.coffsym 00000056 0004 STATIC NONE 00000580 00 =st_fail
00003876	.coffsym 00000057 0004 STATIC NONE 000005c6 00 @000001aa	# st_timeout
00003888	.coffsym 00000058 0004 STATIC NONE 000005fa 00 @000001b5	# st_success
0000389a	.coffsym 00000059 0004 STATIC NONE 0000064c 00 @000001c0	# st_checked
000038ac	.coffsym 0000005a 0004 STATIC NONE 000006ad 00 @000001cb	# st_no_view
000038be	.coffsym 0000005b 0004 STATIC NONE 000006e1 00 @000001d6	# st_view_note
000038d0	.coffsym 0000005c 0004 STATIC NONE 00000715 00 @000001e3	# st_truncated
000038e2	.coffsym 0000005d 0004 STATIC NONE 00000755 00 @000001f0	# st_long_log
000038f4	.coffsym 0000005e 0004 STATIC NONE 00000783 00 @000001fc	# st_folder_bad
00003906	.coffsym 0000005f 0004 STATIC NONE 000007ba 00 @0000020a	# st_default
00003918	.coffsym 00000060 0004 STATIC NONE 00000814 00 =st_probe
0000392a	.coffsym 00000061 0004 STATIC NONE 00000827 00 @00000215	# st_identity
0000393c	.coffsym 00000062 0004 STATIC NONE 00000838 00 @00000221	# st_smoke_file
0000394e	.coffsym 00000063 0004 STATIC NONE 00000845 00 =st_smoke
00003960	.coffsym 00000064 0004 STATIC NONE 0000084d 00 @0000022f	# st_filter
00003972	.coffsym 00000065 0004 STATIC NONE 000008a1 00 @00000239	# st_lean_ext
00003984	.coffsym 00000066 0004 STATIC NONE 000008ad 00 =st_c_ext
00003996	.coffsym 00000067 0004 STATIC NONE 000008b3 00 =st_s_ext
000039a8	.coffsym 00000068 0004 STATIC NONE 000008b9 00 =st_o_ext
000039ba	.coffsym 00000069 0004 STATIC NONE 000008bf 00 @00000245	# st_obj_ext
000039cc	.coffsym 0000006a 0004 STATIC NONE 000008d0 00 @00000250	# st_extensions
000039de	.coffsym 0000006b 0004 STATIC NONE 000008f8 00 @0000025e	# st_switch_8
000039f0	.coffsym 0000006c 0004 STATIC NONE 00000925 00 @0000026a	# st_switch_12
00003a02	.coffsym 0000006d 0004 STATIC NONE 00000945 00 @00000277	# st_route_8
00003a14	.coffsym 0000006e 0004 STATIC NONE 0000097d 00 @00000282	# st_route_12
00003a26	.coffsym 0000006f 0004 STATIC NONE 000009d8 00 =st_steps
00003a38	.coffsym 00000070 0004 STATIC NONE 00000aa8 00 @0000028e	# st_digits
00003a4a	.coffsym 00000071 0004 STATIC NONE 00000ab8 00 @00000298	# st_name_c
00003a5c	.coffsym 00000072 0004 STATIC NONE 00000ac3 00 @000002a2	# st_name_s
00003a6e	.coffsym 00000073 0004 STATIC NONE 00000ace 00 @000002ac	# st_name_list
00003a80	.coffsym 00000074 0004 STATIC NONE 00000ae8 00 @000002b9	# st_view_names
00003a92	.coffsym 00000075 0003 STATIC NONE 00903050 00 =st_flat
00003aa4	.coffsym 00000076 0003 STATIC NONE 00b03058 00 =st_font
00003ab6	.coffsym 00000077 0004 STATIC NONE 00000b00 00 @000002c7	# st_consolas
00003ac8	.coffsym 00000078 0004 STATIC NONE 00000b14 00 @000002d3	# st_anchors
00003ada	.coffsym 00000079 ffff STATIC NONE 0000000b 00 @000002de	# ST_ANCHORS
00003aec	.coffsym 0000007a 0003 STATIC NONE 00b03060 00 @000002e9	# st_bounds
00003afe	.coffsym 0000007b 0003 STATIC NONE 00b03168 00 @000002f3	# st_client
00003b10	.coffsym 0000007c 0003 STATIC NONE 00b03178 00 @000002fd	# st_minimum
00003b22	.coffsym 0000007d 0003 STATIC NONE 00b03188 00 =st_ready
00003b34	.coffsym 0000007e 0001 STATIC NONE 00000000 01 =.text
00003b46	.auxsect 0000007f 00001784 015e 0000 00000000 0000 NONE 0000
00003b58	.coffsym 00000080 0002 STATIC NONE 00000000 01 =.data
00003b6a	.auxsect 00000081 00000000 0000 0000 00000000 0000 NONE 0000
00003b7c	.coffsym 00000082 0003 STATIC NONE 00000000 01 =.bss
00003b8e	.auxsect 00000083 00b0318c 0000 0000 00000000 0000 NONE 0000
00003ba0	.coffsym 00000084 0004 STATIC NONE 00000000 01 =.rdata
00003bb2	.auxsect 00000085 00000bf0 000c 0000 00000000 0000 NONE 0000
00003bc4	.coffsym 00000086 0001 EXTERNAL NONE 00001029 00 @00000308	# win_start
00003bd6	.coffsym 00000087 0000 EXTERNAL NONE 00000000 00 @00000312	# MultiByteToWideChar
00003be8	.coffsym 00000088 0000 EXTERNAL NONE 00000000 00 @00000326	# SetErrorMode
00003bfa	.coffsym 00000089 0000 EXTERNAL NONE 00000000 00 @00000333	# GetModuleFileNameW
00003c0c	.coffsym 0000008a 0000 EXTERNAL NONE 00000000 00 @00000346	# SetCurrentDirectoryW
00003c1e	.coffsym 0000008b 0000 EXTERNAL NONE 00000000 00 @0000035b	# SetEnvironmentVariableW
00003c30	.coffsym 0000008c 0000 EXTERNAL NONE 00000000 00 @00000373	# GetFullPathNameW
00003c42	.coffsym 0000008d 0000 EXTERNAL NONE 00000000 00 @00000384	# CreatePipe
00003c54	.coffsym 0000008e 0000 EXTERNAL NONE 00000000 00 @0000038f	# SetHandleInformation
00003c66	.coffsym 0000008f 0000 EXTERNAL NONE 00000000 00 @000003a4	# CreateFileW
00003c78	.coffsym 00000090 0000 EXTERNAL NONE 00000000 00 @000003b0	# CreateProcessW
00003c8a	.coffsym 00000091 0000 EXTERNAL NONE 00000000 00 @000003bf	# GetLastError
00003c9c	.coffsym 00000092 0000 EXTERNAL NONE 00000000 00 @000003cc	# CloseHandle
00003cae	.coffsym 00000093 0000 EXTERNAL NONE 00000000 00 @000003d8	# GetTickCount
00003cc0	.coffsym 00000094 0000 EXTERNAL NONE 00000000 00 @000003e5	# WaitForSingleObject
00003cd2	.coffsym 00000095 0000 EXTERNAL NONE 00000000 00 @000003f9	# PeekNamedPipe
00003ce4	.coffsym 00000096 0000 EXTERNAL NONE 00000000 00 =ReadFile
00003cf6	.coffsym 00000097 0000 EXTERNAL NONE 00000000 00 @00000407	# GetExitCodeProcess
00003d08	.coffsym 00000098 0000 EXTERNAL NONE 00000000 00 @0000041a	# TerminateProcess
00003d1a	.coffsym 00000099 0000 EXTERNAL NONE 00000000 00 @0000042b	# SetDlgItemTextW
00003d2c	.coffsym 0000009a 0000 EXTERNAL NONE 00000000 00 @0000043b	# GetDlgItem
00003d3e	.coffsym 0000009b 0000 EXTERNAL NONE 00000000 00 @00000446	# EnableWindow
00003d50	.coffsym 0000009c 0000 EXTERNAL NONE 00000000 00 @00000453	# lstrcmpiW
00003d62	.coffsym 0000009d 0000 EXTERNAL NONE 00000000 00 @0000045d	# GetFileAttributesW
00003d74	.coffsym 0000009e 0000 EXTERNAL NONE 00000000 00 @00000470	# GetOpenFileNameW
00003d86	.coffsym 0000009f 0000 EXTERNAL NONE 00000000 00 @00000481	# GetCurrentProcessId
00003d98	.coffsym 000000a0 0000 EXTERNAL NONE 00000000 00 =lstrlenW
00003daa	.coffsym 000000a1 0000 EXTERNAL NONE 00000000 00 @00000495	# WideCharToMultiByte
00003dbc	.coffsym 000000a2 0000 EXTERNAL NONE 00000000 00 =SetTimer
00003dce	.coffsym 000000a3 0000 EXTERNAL NONE 00000000 00 @000004a9	# CreateThread
00003de0	.coffsym 000000a4 0000 EXTERNAL NONE 00000000 00 @000004b6	# KillTimer
00003df2	.coffsym 000000a5 0000 EXTERNAL NONE 00000000 00 @000004c0	# PostQuitMessage
00003e04	.coffsym 000000a6 0000 EXTERNAL NONE 00000000 00 @000004d0	# GetWindowTextLengthW
00003e16	.coffsym 000000a7 0000 EXTERNAL NONE 00000000 00 =lstrcpyW
00003e28	.coffsym 000000a8 0000 EXTERNAL NONE 00000000 00 @000004e5	# SendDlgItemMessageW
00003e3a	.coffsym 000000a9 0000 EXTERNAL NONE 00000000 00 @000004f9	# ShellExecuteW
00003e4c	.coffsym 000000aa 0000 EXTERNAL NONE 00000000 00 @00000507	# GetCommandLineW
00003e5e	.coffsym 000000ab 0000 EXTERNAL NONE 00000000 00 @00000517	# CommandLineToArgvW
00003e70	.coffsym 000000ac 0000 EXTERNAL NONE 00000000 00 @0000052a	# GetModuleHandleW
00003e82	.coffsym 000000ad 0000 EXTERNAL NONE 00000000 00 @0000053b	# CreateDialogParamW
00003e94	.coffsym 000000ae 0000 EXTERNAL NONE 00000000 00 @0000054e	# ShowWindow
00003ea6	.coffsym 000000af 0000 EXTERNAL NONE 00000000 00 @00000559	# UpdateWindow
00003eb8	.coffsym 000000b0 0000 EXTERNAL NONE 00000000 00 @00000566	# GetMessageW
00003eca	.coffsym 000000b1 0000 EXTERNAL NONE 00000000 00 @00000572	# IsDialogMessageW
00003edc	.coffsym 000000b2 0000 EXTERNAL NONE 00000000 00 @00000583	# TranslateMessage
00003eee	.coffsym 000000b3 0000 EXTERNAL NONE 00000000 00 @00000594	# DispatchMessageW
00003f00	.coffsym 000000b4 0000 EXTERNAL NONE 00000000 00 @000005a5	# DestroyWindow
00003f12	.coffsym 000000b5 0000 EXTERNAL NONE 00000000 00 @000005b3	# DeleteObject
00003f24	.coffsym 000000b6 0000 EXTERNAL NONE 00000000 00 @000005c0	# ExitProcess
00003f36	.coffsym 000000b7 0000 EXTERNAL NONE 00000000 00 @000005cc	# MessageBoxW
00003f48	.coffsym 000000b8 0000 EXTERNAL NONE 00000000 00 @000005d8	# DragQueryFileW
00003f5a	.coffsym 000000b9 0000 EXTERNAL NONE 00000000 00 @000005e7	# DragFinish
00003f6c	.coffsym 000000ba 0000 EXTERNAL NONE 00000000 00 @000005f2	# DragAcceptFiles
00003f7e	.coffsym 000000bb 0000 EXTERNAL NONE 00000000 00 =GetDC
00003f90	.coffsym 000000bc 0000 EXTERNAL NONE 00000000 00 @00000602	# GetDeviceCaps
00003fa2	.coffsym 000000bd 0000 EXTERNAL NONE 00000000 00 @00000610	# ReleaseDC
00003fb4	.coffsym 000000be 0000 EXTERNAL NONE 00000000 00 =MulDiv
00003fc6	.coffsym 000000bf 0000 EXTERNAL NONE 00000000 00 @0000061a	# CreateFontW
00003fd8	.coffsym 000000c0 0000 EXTERNAL NONE 00000000 00 @00000626	# GetWindowRect
00003fea	.coffsym 000000c1 0000 EXTERNAL NONE 00000000 00 @00000634	# GetClientRect
00003ffc	.coffsym 000000c2 0000 EXTERNAL NONE 00000000 00 @00000642	# MapWindowPoints
0000400e	.coffsym 000000c3 0000 EXTERNAL NONE 00000000 00 @00000652	# MoveWindow
00004020	.coffsym 000000c4 0000 EXTERNAL NONE 00000000 00 @0000065d	# LocalFree
00004032	.strsize 00000667
00004036	.str 00000004 "OBJECT_DESK"
00004042	.str 00000010 "GUI_DRIVER"
0000404d	.str 0000001b "FIELD_DRIVER"
0000405a	.str 00000028 "WA_TIMEOUT_MS"
00004068	.str 00000036 "wa_buffer"
00004072	.str 00000040 "wa_length"
0000407c	.str 0000004a "wa_reader"
00004086	.str 00000054 "wa_writer"
00004090	.str 0000005e "wa_process"
0000409b	.str 00000069 "wa_inherit"
000040a6	.str 00000074 "wa_lean_path"
000040b3	.str 00000081 "wa_examples"
000040bf	.str 0000008d "ST_VIEW_LIMIT"
000040cd	.str 0000009b "ST_SAMPLE"
000040d7	.str 000000a5 "ST_THEORY"
000040e1	.str 000000af "ST_NATIVE"
000040eb	.str 000000b9 "ST_BROWSE"
000040f5	.str 000000c3 "ST_OUTPUT"
000040ff	.str 000000cd "st_worker"
00004109	.str 000000d7 "st_candidate"
00004116	.str 000000e4 "st_absolute"
00004122	.str 000000f0 "st_hidden"
0000412c	.str 000000fa "st_test_mode"
00004139	.str 00000107 "st_preselect"
00004146	.str 00000114 "st_filedata"
00004152	.str 00000120 "st_display"
0000415d	.str 0000012b "st_invalid"
00004168	.str 00000136 "st_multiple"
00004174	.str 00000142 "st_initial"
0000417f	.str 0000014d "st_selected"
0000418b	.str 00000159 "st_object_info"
0000419a	.str 00000168 "st_object_note"
000041a9	.str 00000177 "st_input_bad"
000041b6	.str 00000184 "st_setup_bad"
000041c3	.str 00000191 "st_start_bad"
000041d0	.str 0000019e "st_inflight"
000041dc	.str 000001aa "st_timeout"
000041e7	.str 000001b5 "st_success"
000041f2	.str 000001c0 "st_checked"
000041fd	.str 000001cb "st_no_view"
00004208	.str 000001d6 "st_view_note"
00004215	.str 000001e3 "st_truncated"
00004222	.str 000001f0 "st_long_log"
0000422e	.str 000001fc "st_folder_bad"
0000423c	.str 0000020a "st_default"
00004247	.str 00000215 "st_identity"
00004253	.str 00000221 "st_smoke_file"
00004261	.str 0000022f "st_filter"
0000426b	.str 00000239 "st_lean_ext"
00004277	.str 00000245 "st_obj_ext"
00004282	.str 00000250 "st_extensions"
00004290	.str 0000025e "st_switch_8"
0000429c	.str 0000026a "st_switch_12"
000042a9	.str 00000277 "st_route_8"
000042b4	.str 00000282 "st_route_12"
000042c0	.str 0000028e "st_digits"
000042ca	.str 00000298 "st_name_c"
000042d4	.str 000002a2 "st_name_s"
000042de	.str 000002ac "st_name_list"
000042eb	.str 000002b9 "st_view_names"
000042f9	.str 000002c7 "st_consolas"
00004305	.str 000002d3 "st_anchors"
00004310	.str 000002de "ST_ANCHORS"
0000431b	.str 000002e9 "st_bounds"
00004325	.str 000002f3 "st_client"
0000432f	.str 000002fd "st_minimum"
0000433a	.str 00000308 "win_start"
00004344	.str 00000312 "MultiByteToWideChar"
00004358	.str 00000326 "SetErrorMode"
00004365	.str 00000333 "GetModuleFileNameW"
00004378	.str 00000346 "SetCurrentDirectoryW"
0000438d	.str 0000035b "SetEnvironmentVariableW"
000043a5	.str 00000373 "GetFullPathNameW"
000043b6	.str 00000384 "CreatePipe"
000043c1	.str 0000038f "SetHandleInformation"
000043d6	.str 000003a4 "CreateFileW"
000043e2	.str 000003b0 "CreateProcessW"
000043f1	.str 000003bf "GetLastError"
000043fe	.str 000003cc "CloseHandle"
0000440a	.str 000003d8 "GetTickCount"
00004417	.str 000003e5 "WaitForSingleObject"
0000442b	.str 000003f9 "PeekNamedPipe"
00004439	.str 00000407 "GetExitCodeProcess"
0000444c	.str 0000041a "TerminateProcess"
0000445d	.str 0000042b "SetDlgItemTextW"
0000446d	.str 0000043b "GetDlgItem"
00004478	.str 00000446 "EnableWindow"
00004485	.str 00000453 "lstrcmpiW"
0000448f	.str 0000045d "GetFileAttributesW"
000044a2	.str 00000470 "GetOpenFileNameW"
000044b3	.str 00000481 "GetCurrentProcessId"
000044c7	.str 00000495 "WideCharToMultiByte"
000044db	.str 000004a9 "CreateThread"
000044e8	.str 000004b6 "KillTimer"
000044f2	.str 000004c0 "PostQuitMessage"
00004502	.str 000004d0 "GetWindowTextLengthW"
00004517	.str 000004e5 "SendDlgItemMessageW"
0000452b	.str 000004f9 "ShellExecuteW"
00004539	.str 00000507 "GetCommandLineW"
00004549	.str 00000517 "CommandLineToArgvW"
0000455c	.str 0000052a "GetModuleHandleW"
0000456d	.str 0000053b "CreateDialogParamW"
00004580	.str 0000054e "ShowWindow"
0000458b	.str 00000559 "UpdateWindow"
00004598	.str 00000566 "GetMessageW"
000045a4	.str 00000572 "IsDialogMessageW"
000045b5	.str 00000583 "TranslateMessage"
000045c6	.str 00000594 "DispatchMessageW"
000045d7	.str 000005a5 "DestroyWindow"
000045e5	.str 000005b3 "DeleteObject"
000045f2	.str 000005c0 "ExitProcess"
000045fe	.str 000005cc "MessageBoxW"
0000460a	.str 000005d8 "DragQueryFileW"
00004619	.str 000005e7 "DragFinish"
00004624	.str 000005f2 "DragAcceptFiles"
00004634	.str 00000602 "GetDeviceCaps"
00004642	.str 00000610 "ReleaseDC"
0000464c	.str 0000061a "CreateFontW"
00004658	.str 00000626 "GetWindowRect"
00004666	.str 00000634 "GetClientRect"
00004674	.str 00000642 "MapWindowPoints"
00004684	.str 00000652 "MoveWindow"
0000468f	.str 0000065d "LocalFree"
00004699	.end
