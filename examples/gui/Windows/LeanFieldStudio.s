.field64 COFF
00000000	.coff64 8664 0004 00000000 00003b4c 000000e0 0000 0004
00000014	.coffsec 00000001 60500020 00001900 000000b4 00002b84 0172 =.text
0000003c	.coffsec 00000002 c0500040 00000000 00000000 00000000 0000 =.data
00000064	.coffsec 00000003 c0500080 00b03190 00000000 00000000 0000 =.bss
0000008c	.coffsec 00000004 40500040 000011d0 000019b4 000039f8 0022 =.rdata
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
00000600	{disp32} je	358
00000606	lea	rsi, [rip + 4199368]	# fixup 00000609 REL32 .bss
0000060d	lea	rdi, [rsi + 2*rax]
00000611	cmp	rdi, rsi
00000614	{disp32} jbe	338
0000061a	sub	rdi, 2
0000061e	cmp	word ptr [rdi], 92
00000622	{disp32} je	324
00000628	cmp	word ptr [rdi], 46
0000062c	jne	-29
0000062e	xor	ebx, ebx
00000630	lea	rax, [rip + 2616]	# fixup 00000633 REL32 .rdata
00000637	mov	rdx, qword ptr [rax + 8*rbx]
0000063b	mov	rcx, rdi
0000063e	call	0	# fixup 0000063f REL32 lstrcmpiW
00000643	test	eax, eax
00000645	je	12
00000647	inc	ebx
00000649	cmp	ebx, 5
0000064c	jb	-30
0000064e	{disp32} jmp	281
00000653	mov	rcx, rsi
00000656	call	0	# fixup 00000657 REL32 GetFileAttributesW
0000065b	cmp	eax, -1
0000065e	{disp32} je	264
00000664	test	eax, 16
00000669	{disp32} jne	253
0000066f	cmp	ebx, 4
00000672	jne	2
00000674	dec	ebx
00000676	cmp	dword ptr [rip + 4206611], 1	# fixup 00000678 REL32 .bss
0000067d	jne	18
0000067f	cmp	dword ptr [rip + 4206639], 0	# fixup 00000681 REL32 .bss
00000686	je	9
00000688	cmp	ebx, 2
0000068b	{disp32} jb	219
00000691	mov	dword ptr [rip + 4206616], ebx	# fixup 00000693 REL32 .bss
00000697	lea	rdi, [rip + 4197808]	# fixup 0000069a REL32 .bss
0000069e	mov	ecx, 65
000006a3	rep		movsq	qword ptr es:[rdi], qword ptr [rsi]
000006a6	mov	rcx, qword ptr [rip + 4197584]	# fixup 000006a9 REL32 .bss
000006ad	mov	edx, 101
000006b2	lea	r8, [rip + 4197808]	# fixup 000006b5 REL32 .bss
000006b9	call	0	# fixup 000006ba REL32 SetDlgItemTextW
000006be	mov	rcx, qword ptr [rip + 4197584]	# fixup 000006c1 REL32 .bss
000006c5	mov	edx, 105
000006ca	mov	r8d, 1
000006d0	call	0	# fixup 000006d1 REL32 CheckDlgButton
000006d5	mov	rcx, qword ptr [rip + 4197584]	# fixup 000006d8 REL32 .bss
000006dc	mov	edx, 106
000006e1	mov	r8d, 0
000006e7	call	0	# fixup 000006e8 REL32 CheckDlgButton
000006ec	mov	edx, 105
000006f1	lea	r8, [rip + 2145]	# fixup 000006f4 REL32 .rdata
000006f8	call	-448
000006fd	cmp	ebx, 2
00000700	jb	38
00000702	je	19
00000704	mov	edx, 105
00000709	lea	r8, [rip + 2246]	# fixup 0000070c REL32 .rdata
00000710	call	-472
00000715	jmp	17
00000717	mov	edx, 105
0000071c	lea	r8, [rip + 2201]	# fixup 0000071f REL32 .rdata
00000723	call	-491
00000728	call	491
0000072d	call	358
00000732	call	240
00000737	cmp	ebx, 3
0000073a	je	7
0000073c	call	2275
00000741	jmp	34
00000743	mov	edx, 114
00000748	lea	r8, [rip + 761]	# fixup 0000074b REL32 .rdata
0000074f	call	-535
00000754	mov	edx, 115
00000759	lea	r8, [rip + 1085]	# fixup 0000075c REL32 .rdata
00000760	call	-552
00000765	mov	eax, 1
0000076a	jmp	19
0000076c	mov	edx, 115
00000771	lea	r8, [rip + 165]	# fixup 00000774 REL32 .rdata
00000778	call	-576
0000077d	xor	eax, eax
0000077f	add	rsp, 32
00000783	pop	rdi
00000784	pop	rsi
00000785	pop	rbx
00000786	ret
00000787	sub	rsp, 40
0000078b	lea	rdx, [rip + 4198848]	# fixup 0000078e REL32 .bss
00000792	mov	r8d, 260
00000798	call	-1769
0000079d	lea	rcx, [rip + 4198848]	# fixup 000007a0 REL32 .bss
000007a4	call	-446
000007a9	add	rsp, 40
000007ad	ret
000007ae	push	rdi
000007af	sub	rsp, 32
000007b3	lea	rdi, [rip + 4197656]	# fixup 000007b6 REL32 .bss
000007ba	mov	ecx, 19
000007bf	xor	eax, eax
000007c1	rep		stosq	qword ptr es:[rdi], rax
000007c4	lea	rcx, [rip + 4197656]	# fixup 000007c7 REL32 .bss
000007cb	mov	dword ptr [rcx], 152
000007d1	mov	rax, qword ptr [rip + 4197584]	# fixup 000007d4 REL32 .bss
000007d8	mov	qword ptr [rcx + 8], rax
000007dc	lea	rax, [rip + 2451]	# fixup 000007df REL32 .rdata
000007e3	mov	qword ptr [rcx + 24], rax
000007e7	mov	dword ptr [rcx + 44], 1
000007ee	lea	rax, [rip + 4198848]	# fixup 000007f1 REL32 .bss
000007f5	mov	word ptr [rax], 0
000007fa	mov	qword ptr [rcx + 48], rax
000007fe	mov	dword ptr [rcx + 56], 260
00000805	mov	dword ptr [rcx + 96], 530444
0000080c	call	0	# fixup 0000080d REL32 GetOpenFileNameW
00000811	test	eax, eax
00000813	je	12
00000815	lea	rcx, [rip + 4198848]	# fixup 00000818 REL32 .bss
0000081c	call	-566
00000821	add	rsp, 32
00000825	pop	rdi
00000826	ret
00000827	sub	rsp, 40
0000082b	mov	eax, dword ptr [rip + 4206616]	# fixup 0000082d REL32 .bss
00000831	cmp	eax, 3
00000834	ja	93
00000836	shl	eax, 2
00000839	mov	dword ptr [rsp + 32], eax
0000083d	cmp	eax, 12
00000840	je	50
00000842	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000845 REL32 .bss
00000849	mov	edx, 105
0000084e	call	0	# fixup 0000084f REL32 IsDlgButtonChecked
00000853	test	eax, eax
00000855	jne	5
00000857	or	dword ptr [rsp + 32], 2
0000085c	mov	rcx, qword ptr [rip + 4197584]	# fixup 0000085f REL32 .bss
00000863	mov	edx, 106
00000868	call	0	# fixup 00000869 REL32 IsDlgButtonChecked
0000086d	and	eax, 1
00000870	or	eax, dword ptr [rsp + 32]
00000874	mov	dword ptr [rip + 4206620], eax	# fixup 00000876 REL32 .bss
0000087a	shl	eax, 4
0000087d	lea	rdx, [rip + 4016]	# fixup 00000880 REL32 .rdata
00000884	mov	r8, qword ptr [rdx + rax + 8]
00000889	mov	edx, 107
0000088e	call	-854
00000893	add	rsp, 40
00000897	ret
00000898	sub	rsp, 40
0000089c	mov	edx, 102
000008a1	mov	r8d, 1
000008a7	call	-822
000008ac	mov	edx, 103
000008b1	mov	r8d, 1
000008b7	call	-838
000008bc	mov	edx, 104
000008c1	mov	r8d, 1
000008c7	call	-854
000008cc	xor	eax, eax
000008ce	cmp	dword ptr [rip + 4206615], 3	# fixup 000008d0 REL32 .bss
000008d5	setb	al
000008d8	mov	dword ptr [rsp + 32], eax
000008dc	mov	edx, 105
000008e1	mov	r8d, eax
000008e4	call	-883
000008e9	mov	eax, dword ptr [rsp + 32]
000008ed	mov	edx, 106
000008f2	mov	r8d, eax
000008f5	call	-900
000008fa	xor	eax, eax
000008fc	cmp	dword ptr [rip + 4206615], 4	# fixup 000008fe REL32 .bss
00000903	setb	al
00000906	mov	edx, 108
0000090b	mov	r8d, eax
0000090e	call	-925
00000913	add	rsp, 40
00000917	ret
00000918	sub	rsp, 40
0000091c	mov	edx, 109
00000921	mov	r8d, 0
00000927	call	-950
0000092c	mov	edx, 110
00000931	mov	r8d, 0
00000937	call	-966
0000093c	mov	edx, 111
00000941	mov	r8d, 0
00000947	call	-982
0000094c	mov	edx, 112
00000951	mov	r8d, 0
00000957	call	-998
0000095c	mov	edx, 113
00000961	mov	r8d, 0
00000967	call	-1014
0000096c	mov	edx, 116
00000971	lea	r8, [rip + 164]	# fixup 00000974 REL32 .rdata
00000978	call	-1088
0000097d	mov	edx, 114
00000982	lea	r8, [rip + 164]	# fixup 00000985 REL32 .rdata
00000989	call	-1105
0000098e	add	rsp, 40
00000992	ret
00000993	lea	r8, [rip + 4224]	# fixup 00000996 REL32 .rdata
0000099a	mov	edx, eax
0000099c	mov	ecx, 8
000009a1	rol	edx, 4
000009a4	mov	eax, edx
000009a6	and	eax, 15
000009a9	movzx	eax, byte ptr [r8 + rax]
000009ae	stosw
000009b0	dec	ecx
000009b2	jne	-19
000009b4	ret
000009b5	push	rdi
000009b6	sub	rsp, 32
000009ba	mov	eax, dword ptr [rip + 4206612]	# fixup 000009bc REL32 .bss
000009c0	dec	eax
000009c2	cmp	eax, 1
000009c5	jbe	101
000009c7	lea	rdi, [rip + 4198848]	# fixup 000009ca REL32 .bss
000009ce	movabs	rax, 30399748463984706
000009d8	stosq
000009da	mov	eax, 2949220
000009df	stosd
000009e0	call	0	# fixup 000009e1 REL32 GetCurrentProcessId
000009e5	call	-87
000009ea	mov	ax, 45
000009ee	stosw
000009f0	call	0	# fixup 000009f1 REL32 GetTickCount
000009f5	call	-103
000009fa	mov	ax, 45
000009fe	stosw
00000a00	inc	dword ptr [rip + 4206624]	# fixup 00000a02 REL32 .bss
00000a06	mov	eax, dword ptr [rip + 4206624]	# fixup 00000a08 REL32 .bss
00000a0c	call	-126
00000a11	xor	eax, eax
00000a13	stosw
00000a15	lea	rcx, [rip + 4198848]	# fixup 00000a18 REL32 .bss
00000a1c	lea	rdx, [rip + 4198328]	# fixup 00000a1f REL32 .bss
00000a23	call	-1164
00000a28	test	eax, eax
00000a2a	je	45
00000a2c	lea	rcx, [rip + 4198328]	# fixup 00000a2f REL32 .bss
00000a33	call	0	# fixup 00000a34 REL32 lstrlenW
00000a38	cmp	eax, 236
00000a3d	ja	24
00000a3f	lea	rcx, [rip + 4198328]	# fixup 00000a42 REL32 .bss
00000a46	call	0	# fixup 00000a47 REL32 GetFileAttributesW
00000a4b	cmp	eax, -1
00000a4e	jne	7
00000a50	mov	eax, 1
00000a55	jmp	2
00000a57	xor	eax, eax
00000a59	add	rsp, 32
00000a5d	pop	rdi
00000a5e	ret
00000a5f	sub	rsp, 72
00000a63	mov	al, 34
00000a65	stosb
00000a66	mov	r8, rcx
00000a69	mov	r9d, 4294967295
00000a6f	mov	ecx, 65001
00000a74	mov	edx, 128
00000a79	mov	qword ptr [rsp + 32], rdi
00000a7e	mov	qword ptr [rsp + 40], 800
00000a87	mov	qword ptr [rsp + 48], 0
00000a90	mov	qword ptr [rsp + 56], 0
00000a99	call	0	# fixup 00000a9a REL32 WideCharToMultiByte
00000a9e	test	eax, eax
00000aa0	je	13
00000aa2	lea	rdi, [rdi + rax - 1]
00000aa7	mov	al, 34
00000aa9	stosb
00000aaa	mov	eax, 1
00000aaf	add	rsp, 72
00000ab3	ret
00000ab4	push	rsi
00000ab5	push	rdi
00000ab6	sub	rsp, 56
00000aba	cmp	qword ptr [rip + 4197591], 0	# fixup 00000abd REL32 .bss
00000ac2	{disp32} jne	439
00000ac8	cmp	dword ptr [rip + 4206615], 3	# fixup 00000aca REL32 .bss
00000acf	{disp32} ja	426
00000ad5	lea	rcx, [rip + 4194324]	# fixup 00000ad8 REL32 .bss
00000adc	call	0	# fixup 00000add REL32 SetCurrentDirectoryW
00000ae1	test	eax, eax
00000ae3	{disp32} je	370
00000ae9	call	-711
00000aee	call	-475
00000af3	call	-323
00000af8	test	eax, eax
00000afa	{disp32} je	347
00000b00	mov	eax, dword ptr [rip + 4206620]	# fixup 00000b02 REL32 .bss
00000b06	mov	dword ptr [rip + 4206632], eax	# fixup 00000b08 REL32 .bss
00000b0c	shl	eax, 4
00000b0f	lea	rsi, [rip + 4016]	# fixup 00000b12 REL32 .rdata
00000b16	mov	rsi, qword ptr [rsi + rax]
00000b1a	lea	rdi, [rip + 4202512]	# fixup 00000b1d REL32 .bss
00000b21	lodsb
00000b22	test	al, al
00000b24	je	3
00000b26	stosb
00000b27	jmp	-8
00000b29	lea	rcx, [rip + 4197808]	# fixup 00000b2c REL32 .bss
00000b30	call	-214
00000b35	test	eax, eax
00000b37	{disp32} je	286
00000b3d	mov	al, 32
00000b3f	stosb
00000b40	lea	rcx, [rip + 4198328]	# fixup 00000b43 REL32 .bss
00000b47	call	-237
00000b4c	test	eax, eax
00000b4e	{disp32} je	263
00000b54	xor	eax, eax
00000b56	stosb
00000b57	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000b5a REL32 .bss
00000b5e	mov	edx, 116
00000b63	lea	r8, [rip + 4198328]	# fixup 00000b66 REL32 .bss
00000b6a	call	0	# fixup 00000b6b REL32 SetDlgItemTextW
00000b6f	mov	dword ptr [rip + 4206624], 0	# fixup 00000b71 REL32 .bss
00000b79	mov	dword ptr [rip + 4194308], 0	# fixup 00000b7b REL32 .bss
00000b83	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000b86 REL32 .bss
00000b8a	mov	edx, 33
00000b8f	mov	r8d, 160
00000b95	xor	r9d, r9d
00000b98	call	0	# fixup 00000b99 REL32 SetTimer
00000b9d	test	rax, rax
00000ba0	{disp32} je	181
00000ba6	xor	ecx, ecx
00000ba8	xor	edx, edx
00000baa	lea	r8, [rip + 213]
00000bb1	xor	r9d, r9d
00000bb4	mov	qword ptr [rsp + 32], 0
00000bbd	mov	qword ptr [rsp + 40], 0
00000bc6	call	0	# fixup 00000bc7 REL32 CreateThread
00000bcb	test	rax, rax
00000bce	je	122
00000bd0	mov	qword ptr [rip + 4197592], rax	# fixup 00000bd3 REL32 .bss
00000bd7	mov	edx, 108
00000bdc	mov	r8d, 0
00000be2	call	-1649
00000be7	mov	edx, 105
00000bec	mov	r8d, 0
00000bf2	call	-1665
00000bf7	mov	edx, 106
00000bfc	mov	r8d, 0
00000c02	call	-1681
00000c07	mov	edx, 102
00000c0c	mov	r8d, 0
00000c12	call	-1697
00000c17	mov	edx, 103
00000c1c	mov	r8d, 0
00000c22	call	-1713
00000c27	mov	edx, 104
00000c2c	mov	r8d, 0
00000c32	call	-1729
00000c37	mov	edx, 115
00000c3c	lea	r8, [rip + 1362]	# fixup 00000c3f REL32 .rdata
00000c43	call	-1803
00000c48	jmp	53
00000c4a	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000c4d REL32 .bss
00000c51	mov	edx, 33
00000c56	call	0	# fixup 00000c57 REL32 KillTimer
00000c5b	mov	edx, 115
00000c60	lea	r8, [rip + 1279]	# fixup 00000c63 REL32 .rdata
00000c67	call	-1839
00000c6c	cmp	dword ptr [rip + 4206611], 0	# fixup 00000c6e REL32 .bss
00000c73	je	10
00000c75	mov	ecx, 2
00000c7a	call	0	# fixup 00000c7b REL32 PostQuitMessage
00000c7f	add	rsp, 56
00000c83	pop	rdi
00000c84	pop	rsi
00000c85	ret
00000c86	lea	rcx, [rip + 4202512]	# fixup 00000c89 REL32 .bss
00000c8d	xor	edx, edx
00000c8f	{disp32} jmp	-2829
00000c94	sub	rsp, 40
00000c98	mov	rcx, qword ptr [rip + 4197592]	# fixup 00000c9b REL32 .bss
00000c9f	test	rcx, rcx
00000ca2	{disp32} je	255
00000ca8	xor	edx, edx
00000caa	call	0	# fixup 00000cab REL32 WaitForSingleObject
00000caf	cmp	eax, 258
00000cb4	jne	34
00000cb6	mov	eax, dword ptr [rip + 4194312]	# fixup 00000cb8 REL32 .bss
00000cbc	cmp	eax, dword ptr [rip + 4206628]	# fixup 00000cbe REL32 .bss
00000cc2	{disp32} je	223
00000cc8	mov	dword ptr [rip + 4206628], eax	# fixup 00000cca REL32 .bss
00000cce	call	725
00000cd3	{disp32} jmp	207
00000cd8	test	eax, eax
00000cda	{disp32} jne	199
00000ce0	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000ce3 REL32 .bss
00000ce7	mov	edx, 33
00000cec	call	0	# fixup 00000ced REL32 KillTimer
00000cf1	mov	rcx, qword ptr [rip + 4197592]	# fixup 00000cf4 REL32 .bss
00000cf8	call	0	# fixup 00000cf9 REL32 CloseHandle
00000cfd	mov	qword ptr [rip + 4197588], 0	# fixup 00000d00 REL32 .bss
00000d08	call	-1141
00000d0d	mov	edx, 109
00000d12	mov	r8d, 1
00000d18	call	-1959
00000d1d	call	646
00000d22	call	427
00000d27	call	128
00000d2c	mov	eax, dword ptr [rip + 4206612]	# fixup 00000d2e REL32 .bss
00000d32	dec	eax
00000d34	cmp	eax, 1
00000d37	ja	110
00000d39	cmp	dword ptr [rip + 4194319], 0	# fixup 00000d3b REL32 .bss
00000d40	jne	91
00000d42	test	eax, eax
00000d44	jne	83
00000d46	mov	dword ptr [rsp + 32], 111
00000d4e	cmp	dword ptr [rip + 4206615], 2	# fixup 00000d50 REL32 .bss
00000d55	jae	8
00000d57	mov	dword ptr [rsp + 32], 110
00000d5f	mov	ecx, dword ptr [rsp + 32]
00000d63	call	734
00000d68	cmp	dword ptr [rip + 4206643], 0	# fixup 00000d6a REL32 .bss
00000d6f	je	44
00000d71	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000d74 REL32 .bss
00000d78	mov	edx, 114
00000d7d	call	0	# fixup 00000d7e REL32 GetDlgItem
00000d82	mov	rcx, rax
00000d85	call	0	# fixup 00000d86 REL32 GetWindowTextLengthW
00000d8a	test	eax, eax
00000d8c	je	15
00000d8e	inc	dword ptr [rsp + 32]
00000d92	cmp	dword ptr [rsp + 32], 112
00000d97	jbe	-58
00000d99	xor	ecx, ecx
00000d9b	jmp	5
00000d9d	mov	ecx, 1
00000da2	call	0	# fixup 00000da3 REL32 PostQuitMessage
00000da7	add	rsp, 40
00000dab	ret
00000dac	sub	rsp, 40
00000db0	mov	eax, dword ptr [rip + 4194320]	# fixup 00000db2 REL32 .bss
00000db6	cmp	eax, -1
00000db9	jne	56
00000dbb	mov	eax, dword ptr [rip + 4194316]	# fixup 00000dbd REL32 .bss
00000dc1	cmp	eax, 1460
00000dc6	je	24
00000dc8	cmp	eax, 122
00000dcb	je	19
00000dcd	mov	edx, 115
00000dd2	lea	r8, [rip + 1279]	# fixup 00000dd5 REL32 .rdata
00000dd9	call	-2209
00000dde	jmp	115
00000de0	mov	edx, 115
00000de5	lea	r8, [rip + 1563]	# fixup 00000de8 REL32 .rdata
00000dec	call	-2228
00000df1	jmp	96
00000df3	test	eax, eax
00000df5	je	19
00000df7	mov	edx, 115
00000dfc	lea	r8, [rip + 1487]	# fixup 00000dff REL32 .rdata
00000e03	call	-2251
00000e08	jmp	73
00000e0a	cmp	dword ptr [rip + 4206631], 12	# fixup 00000e0c REL32 .bss
00000e11	jne	19
00000e13	mov	edx, 115
00000e18	lea	r8, [rip + 1761]	# fixup 00000e1b REL32 .rdata
00000e1f	call	-2279
00000e24	jmp	45
00000e26	test	byte ptr [rip + 4206631], 1	# fixup 00000e28 REL32 .bss
00000e2d	je	19
00000e2f	mov	edx, 115
00000e34	lea	r8, [rip + 1691]	# fixup 00000e37 REL32 .rdata
00000e3b	call	-2307
00000e40	jmp	17
00000e42	mov	edx, 115
00000e47	lea	r8, [rip + 1633]	# fixup 00000e4a REL32 .rdata
00000e4e	call	-2326
00000e53	add	rsp, 40
00000e57	ret
00000e58	push	rdi
00000e59	sub	rsp, 32
00000e5d	sub	ecx, 110
00000e60	cmp	ecx, 2
00000e63	ja	101
00000e65	mov	edi, ecx
00000e67	lea	rcx, [rip + 4199888]	# fixup 00000e6a REL32 .bss
00000e6e	lea	rdx, [rip + 4198328]	# fixup 00000e71 REL32 .bss
00000e75	call	0	# fixup 00000e76 REL32 lstrcpyW
00000e7a	lea	rcx, [rip + 4199888]	# fixup 00000e7d REL32 .bss
00000e81	call	0	# fixup 00000e82 REL32 lstrlenW
00000e86	lea	rdx, [rip + 4199888]	# fixup 00000e89 REL32 .bss
00000e8d	lea	rdx, [rdx + 2*rax]
00000e91	lea	rcx, [rip + 4288]	# fixup 00000e94 REL32 .rdata
00000e98	mov	rcx, qword ptr [rcx + 8*rdi]
00000e9c	mov	r8d, 32
00000ea2	call	-3571
00000ea7	test	eax, eax
00000ea9	je	31
00000eab	lea	rcx, [rip + 4199888]	# fixup 00000eae REL32 .bss
00000eb2	call	0	# fixup 00000eb3 REL32 GetFileAttributesW
00000eb7	cmp	eax, -1
00000eba	je	14
00000ebc	test	eax, 16
00000ec1	jne	7
00000ec3	mov	eax, 1
00000ec8	jmp	2
00000eca	xor	eax, eax
00000ecc	add	rsp, 32
00000ed0	pop	rdi
00000ed1	ret
00000ed2	push	rbx
00000ed3	sub	rsp, 32
00000ed7	lea	rcx, [rip + 4198328]	# fixup 00000eda REL32 .bss
00000ede	call	0	# fixup 00000edf REL32 GetFileAttributesW
00000ee3	cmp	eax, -1
00000ee6	je	52
00000ee8	test	eax, 16
00000eed	je	45
00000eef	mov	edx, 113
00000ef4	mov	r8d, 1
00000efa	call	-2441
00000eff	mov	ebx, 110
00000f04	mov	ecx, ebx
00000f06	call	-179
00000f0b	mov	edx, ebx
00000f0d	mov	r8d, eax
00000f10	call	-2463
00000f15	inc	ebx
00000f17	cmp	ebx, 112
00000f1a	jbe	-24
00000f1c	add	rsp, 32
00000f20	pop	rbx
00000f21	ret
00000f22	push	rsi
00000f23	push	rdi
00000f24	sub	rsp, 56
00000f28	lea	rdi, [rip + 5255228]	# fixup 00000f2b REL32 .bss
00000f2f	test	r9d, r9d
00000f32	je	81
00000f34	lea	rsi, [rip + 9449552]	# fixup 00000f37 REL32 .bss
00000f3b	mov	ecx, 65001
00000f40	xor	edx, edx
00000f42	mov	qword ptr [rsp + 32], rsi
00000f47	mov	qword ptr [rsp + 40], 1048576
00000f50	call	0	# fixup 00000f51 REL32 MultiByteToWideChar
00000f55	test	eax, eax
00000f57	je	44
00000f59	mov	ecx, eax
00000f5b	xor	edx, edx
00000f5d	lodsw
00000f5f	test	ax, ax
00000f62	jne	4
00000f64	mov	ax, 65533
00000f68	cmp	ax, 10
00000f6c	jne	15
00000f6e	cmp	dx, 13
00000f72	je	9
00000f74	mov	word ptr [rdi], 13
00000f79	add	rdi, 2
00000f7d	stosw
00000f7f	mov	edx, eax
00000f81	dec	ecx
00000f83	jne	-40
00000f85	xor	eax, eax
00000f87	stosw
00000f89	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000f8c REL32 .bss
00000f90	mov	edx, 114
00000f95	lea	r8, [rip + 5255228]	# fixup 00000f98 REL32 .bss
00000f9c	call	0	# fixup 00000f9d REL32 SetDlgItemTextW
00000fa1	add	rsp, 56
00000fa5	pop	rdi
00000fa6	pop	rsi
00000fa7	ret
00000fa8	sub	rsp, 40
00000fac	mov	r9d, dword ptr [rip + 4194312]	# fixup 00000faf REL32 .bss
00000fb3	lea	r8, [rip]	# fixup 00000fb6 REL32 .bss
00000fba	cmp	r9d, 1048576
00000fc1	jbe	14
00000fc3	lea	r8, [r8 + r9 - 1048576]
00000fcb	mov	r9d, 1048576
00000fd1	call	-180
00000fd6	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000fd9 REL32 .bss
00000fdd	mov	edx, 114
00000fe2	mov	r8d, 177
00000fe8	mov	r9d, 2147483647
00000fee	mov	qword ptr [rsp + 32], 2147483647
00000ff7	call	0	# fixup 00000ff8 REL32 SendDlgItemMessageW
00000ffc	mov	rcx, qword ptr [rip + 4197584]	# fixup 00000fff REL32 .bss
00001003	mov	edx, 114
00001008	mov	r8d, 183
0000100e	xor	r9d, r9d
00001011	mov	qword ptr [rsp + 32], 0
0000101a	call	0	# fixup 0000101b REL32 SendDlgItemMessageW
0000101f	add	rsp, 40
00001023	ret
00001024	push	rbx
00001025	sub	rsp, 64
00001029	mov	dword ptr [rsp + 56], 1
00001031	lea	rcx, [rip + 4199888]	# fixup 00001034 REL32 .bss
00001038	lea	rdx, [rip + 4197808]	# fixup 0000103b REL32 .bss
0000103f	call	0	# fixup 00001040 REL32 lstrcpyW
00001044	jmp	26
00001046	push	rbx
00001047	sub	rsp, 64
0000104b	mov	dword ptr [rsp + 56], 0
00001053	call	-512
00001058	test	eax, eax
0000105a	{disp32} je	237
00001060	mov	dword ptr [rip + 4206640], 0	# fixup 00001062 REL32 .bss
0000106a	lea	rcx, [rip + 4199888]	# fixup 0000106d REL32 .bss
00001071	mov	edx, 2147483648
00001076	mov	r8d, 1
0000107c	xor	r9d, r9d
0000107f	mov	qword ptr [rsp + 32], 3
00001088	mov	qword ptr [rsp + 40], 128
00001091	mov	qword ptr [rsp + 48], 0
0000109a	call	0	# fixup 0000109b REL32 CreateFileW
0000109f	cmp	rax, -1
000010a3	{disp32} je	164
000010a9	mov	rbx, rax
000010ac	mov	rcx, rax
000010af	lea	rdx, [rip + 4206648]	# fixup 000010b2 REL32 .bss
000010b6	mov	r8d, 1048577
000010bc	lea	r9, [rip + 4206644]	# fixup 000010bf REL32 .bss
000010c3	mov	qword ptr [rsp + 32], 0
000010cc	call	0	# fixup 000010cd REL32 ReadFile
000010d1	mov	rcx, rbx
000010d4	mov	ebx, eax
000010d6	call	0	# fixup 000010d7 REL32 CloseHandle
000010db	test	ebx, ebx
000010dd	je	110
000010df	mov	r9d, dword ptr [rip + 4206644]	# fixup 000010e2 REL32 .bss
000010e6	cmp	r9d, 1048576
000010ed	jbe	6
000010ef	mov	r9d, 1048576
000010f5	lea	r8, [rip + 4206648]	# fixup 000010f8 REL32 .bss
000010fc	call	-479
00001101	cmp	dword ptr [rip + 4206640], 1048576	# fixup 00001103 REL32 .bss
0000110b	ja	45
0000110d	cmp	dword ptr [rsp + 56], 0
00001112	je	19
00001114	mov	edx, 115
00001119	lea	r8, [rip + 682]	# fixup 0000111c REL32 .rdata
00001120	call	-3048
00001125	jmp	108
00001127	mov	edx, 115
0000112c	lea	r8, [rip + 1898]	# fixup 0000112f REL32 .rdata
00001133	call	-3067
00001138	jmp	89
0000113a	mov	edx, 115
0000113f	lea	r8, [rip + 1980]	# fixup 00001142 REL32 .rdata
00001146	call	-3086
0000114b	jmp	70
0000114d	mov	dword ptr [rip + 4206640], 0	# fixup 0000114f REL32 .bss
00001157	mov	edx, 114
0000115c	lea	r8, [rip + 164]	# fixup 0000115f REL32 .rdata
00001163	call	-3115
00001168	cmp	dword ptr [rsp + 56], 0
0000116d	je	19
0000116f	mov	edx, 115
00001174	lea	r8, [rip + 1149]	# fixup 00001177 REL32 .rdata
0000117b	call	-3139
00001180	jmp	17
00001182	mov	edx, 115
00001187	lea	r8, [rip + 1846]	# fixup 0000118a REL32 .rdata
0000118e	call	-3158
00001193	add	rsp, 64
00001197	pop	rbx
00001198	ret
00001199	sub	rsp, 56
0000119d	lea	rcx, [rip + 4198328]	# fixup 000011a0 REL32 .bss
000011a4	call	0	# fixup 000011a5 REL32 GetFileAttributesW
000011a9	cmp	eax, -1
000011ac	je	55
000011ae	test	eax, 16
000011b3	je	48
000011b5	mov	rcx, qword ptr [rip + 4197584]	# fixup 000011b8 REL32 .bss
000011bc	xor	edx, edx
000011be	lea	r8, [rip + 4198328]	# fixup 000011c1 REL32 .bss
000011c5	xor	r9d, r9d
000011c8	mov	qword ptr [rsp + 32], 0
000011d1	mov	qword ptr [rsp + 40], 1
000011da	call	0	# fixup 000011db REL32 ShellExecuteW
000011df	cmp	rax, 32
000011e3	ja	17
000011e5	mov	edx, 115
000011ea	lea	r8, [rip + 2090]	# fixup 000011ed REL32 .rdata
000011f1	call	-3257
000011f6	add	rsp, 56
000011fa	ret
000011fb	movzx	eax, byte ptr [rdx]
000011fe	cmp	word ptr [rcx], ax
00001201	jne	13
00001203	test	eax, eax
00001205	je	9
00001207	add	rcx, 2
0000120b	inc	rdx
0000120e	jmp	-21
00001210	ret
00001211	and	rsp, -16
00001215	sub	rsp, 64
00001219	cld
0000121a	mov	dword ptr [rip + 4206612], 4	# fixup 0000121c REL32 .bss
00001224	call	0	# fixup 00001225 REL32 GetCommandLineW
00001229	mov	rcx, rax
0000122c	lea	rdx, [rip + 4206608]	# fixup 0000122f REL32 .bss
00001233	call	0	# fixup 00001234 REL32 CommandLineToArgvW
00001238	test	rax, rax
0000123b	{disp32} je	512
00001241	mov	rbx, rax
00001244	mov	qword ptr [rip + 4197600], rax	# fixup 00001247 REL32 .bss
0000124b	mov	eax, dword ptr [rip + 4206608]	# fixup 0000124d REL32 .bss
00001251	cmp	eax, 1
00001254	{disp32} je	178
0000125a	cmp	eax, 2
0000125d	{disp32} je	135
00001263	cmp	eax, 3
00001266	jne	58
00001268	mov	rcx, qword ptr [rbx + 8]
0000126c	lea	rdx, [rip + 2443]	# fixup 0000126f REL32 .rdata
00001273	call	-125
00001278	{disp32} jne	451
0000127e	mov	dword ptr [rip + 4206608], 1	# fixup 00001280 REL32 .bss
00001288	mov	rcx, qword ptr [rbx + 16]
0000128c	lea	rdx, [rip + 4198328]	# fixup 0000128f REL32 .bss
00001293	call	-3324
00001298	test	eax, eax
0000129a	{disp32} je	417
000012a0	jmp	106
000012a2	cmp	eax, 4
000012a5	jne	62
000012a7	mov	rcx, qword ptr [rbx + 8]
000012ab	lea	rdx, [rip + 2430]	# fixup 000012ae REL32 .rdata
000012b2	call	-188
000012b7	{disp32} jne	388
000012bd	mov	dword ptr [rip + 4206608], 1	# fixup 000012bf REL32 .bss
000012c7	mov	rcx, qword ptr [rbx + 24]
000012cb	lea	rdx, [rip + 4198328]	# fixup 000012ce REL32 .bss
000012d2	call	-3387
000012d7	test	eax, eax
000012d9	{disp32} je	354
000012df	mov	rcx, qword ptr [rbx + 16]
000012e3	jmp	9
000012e5	{disp32} jmp	343
000012ea	mov	rcx, qword ptr [rbx + 8]
000012ee	lea	rdx, [rip + 4198848]	# fixup 000012f1 REL32 .bss
000012f5	call	-3422
000012fa	test	eax, eax
000012fc	{disp32} je	319
00001302	mov	dword ptr [rip + 4206636], 1	# fixup 00001304 REL32 .bss
0000130c	mov	rcx, qword ptr [rip + 4197600]	# fixup 0000130f REL32 .bss
00001313	call	0	# fixup 00001314 REL32 LocalFree
00001318	call	-4670
0000131d	test	eax, eax
0000131f	{disp32} je	227
00001325	xor	ecx, ecx
00001327	call	0	# fixup 00001328 REL32 GetModuleHandleW
0000132c	mov	rcx, rax
0000132f	mov	edx, 100
00001334	xor	r8d, r8d
00001337	lea	r9, [rip + 269]
0000133e	mov	qword ptr [rsp + 32], 0
00001347	call	0	# fixup 00001348 REL32 CreateDialogParamW
0000134c	test	rax, rax
0000134f	{disp32} je	179
00001355	cmp	dword ptr [rip + 4206611], 0	# fixup 00001357 REL32 .bss
0000135c	je	20
0000135e	cmp	dword ptr [rip + 4206615], 3	# fixup 00001360 REL32 .bss
00001365	{disp32} ja	214
0000136b	call	-2236
00001370	jmp	29
00001372	mov	rcx, qword ptr [rip + 4197584]	# fixup 00001375 REL32 .bss
00001379	mov	edx, 5
0000137e	call	0	# fixup 0000137f REL32 ShowWindow
00001383	mov	rcx, qword ptr [rip + 4197584]	# fixup 00001386 REL32 .bss
0000138a	call	0	# fixup 0000138b REL32 UpdateWindow
0000138f	lea	rcx, [rip + 4197608]	# fixup 00001392 REL32 .bss
00001396	xor	edx, edx
00001398	xor	r8d, r8d
0000139b	xor	r9d, r9d
0000139e	call	0	# fixup 0000139f REL32 GetMessageW
000013a3	test	eax, eax
000013a5	{disp32} js	150
000013ab	je	49
000013ad	mov	rcx, qword ptr [rip + 4197584]	# fixup 000013b0 REL32 .bss
000013b4	lea	rdx, [rip + 4197608]	# fixup 000013b7 REL32 .bss
000013bb	call	0	# fixup 000013bc REL32 IsDialogMessageW
000013c0	test	eax, eax
000013c2	jne	-53
000013c4	lea	rcx, [rip + 4197608]	# fixup 000013c7 REL32 .bss
000013cb	call	0	# fixup 000013cc REL32 TranslateMessage
000013d0	lea	rcx, [rip + 4197608]	# fixup 000013d3 REL32 .bss
000013d7	call	0	# fixup 000013d8 REL32 DispatchMessageW
000013dc	jmp	-79
000013de	mov	ebx, dword ptr [rip + 4197624]	# fixup 000013e0 REL32 .bss
000013e4	mov	rcx, qword ptr [rip + 4197584]	# fixup 000013e7 REL32 .bss
000013eb	call	0	# fixup 000013ec REL32 DestroyWindow
000013f0	mov	rcx, qword ptr [rip + 11546712]	# fixup 000013f3 REL32 .bss
000013f7	test	rcx, rcx
000013fa	je	5
000013fc	call	0	# fixup 000013fd REL32 DeleteObject
00001401	mov	ecx, ebx
00001403	call	0	# fixup 00001404 REL32 ExitProcess
00001408	cmp	dword ptr [rip + 4206611], 0	# fixup 0000140a REL32 .bss
0000140f	jne	48
00001411	lea	rcx, [rip + 1222]	# fixup 00001414 REL32 .rdata
00001418	lea	rdx, [rip + 4200464]	# fixup 0000141b REL32 .bss
0000141f	mov	r8d, 1024
00001425	call	-4982
0000142a	xor	ecx, ecx
0000142c	lea	rdx, [rip + 4200464]	# fixup 0000142f REL32 .bss
00001433	xor	r8d, r8d
00001436	mov	r9d, 16
0000143c	call	0	# fixup 0000143d REL32 MessageBoxW
00001441	mov	ecx, 2
00001446	call	0	# fixup 00001447 REL32 ExitProcess
0000144b	push	rbx
0000144c	push	rsi
0000144d	push	rdi
0000144e	sub	rsp, 112
00001452	mov	rbx, rcx
00001455	cmp	edx, 272
0000145b	{disp32} je	574
00001461	cmp	edx, 36
00001464	{disp32} je	1126
0000146a	cmp	edx, 5
0000146d	{disp32} je	1167
00001473	cmp	edx, 16
00001476	{disp32} je	492
0000147c	cmp	edx, 275
00001482	{disp32} je	303
00001488	cmp	edx, 563
0000148e	{disp32} je	311
00001494	cmp	edx, 273
0000149a	{disp32} jne	494
000014a0	cmp	r8d, 2
000014a4	{disp32} je	446
000014aa	cmp	qword ptr [rip + 4197591], 0	# fixup 000014ad REL32 .bss
000014b2	{disp32} jne	470
000014b8	cmp	r8d, 102
000014bc	{disp32} je	153
000014c2	cmp	r8d, 103
000014c6	{disp32} je	153
000014cc	cmp	r8d, 104
000014d0	{disp32} je	188
000014d6	cmp	r8d, 105
000014da	{disp32} je	195
000014e0	cmp	r8d, 106
000014e4	{disp32} je	185
000014ea	cmp	r8d, 108
000014ee	{disp32} je	185
000014f4	cmp	r8d, 109
000014f8	je	49
000014fa	cmp	r8d, 113
000014fe	je	33
00001500	cmp	r8d, 110
00001504	{disp32} jb	388
0000150a	cmp	r8d, 112
0000150e	{disp32} ja	378
00001514	mov	ecx, r8d
00001517	call	-1238
0000151c	{disp32} jmp	369
00001521	call	-909
00001526	{disp32} jmp	359
0000152b	call	-1416
00001530	call	-1929
00001535	cmp	dword ptr [rip + 4194308], 1048576	# fixup 00001537 REL32 .bss
0000153f	{disp32} jbe	333
00001545	mov	edx, 115
0000154a	lea	r8, [rip + 2044]	# fixup 0000154d REL32 .rdata
00001551	call	-4121
00001556	{disp32} jmp	311
0000155b	call	-3506
00001560	{disp32} jmp	301
00001565	lea	rcx, [rip + 2387]	# fixup 00001568 REL32 .rdata
0000156c	call	-3562
00001571	test	eax, eax
00001573	{disp32} je	281
00001579	mov	rcx, qword ptr [rip + 4197584]	# fixup 0000157c REL32 .bss
00001580	mov	edx, 106
00001585	mov	r8d, 1
0000158b	call	0	# fixup 0000158c REL32 CheckDlgButton
00001590	jmp	17
00001592	lea	rcx, [rip + 2407]	# fixup 00001595 REL32 .rdata
00001599	call	-3607
0000159e	{disp32} jmp	239
000015a3	call	-3457
000015a8	{disp32} jmp	229
000015ad	call	-2814
000015b2	{disp32} jmp	219
000015b7	cmp	r8d, 33
000015bb	{disp32} jne	205
000015c1	call	-2354
000015c6	{disp32} jmp	199
000015cb	mov	rsi, r8
000015ce	cmp	qword ptr [rip + 4197591], 0	# fixup 000015d1 REL32 .bss
000015d6	{disp32} jne	130
000015dc	mov	rcx, rsi
000015df	mov	edx, 4294967295
000015e4	xor	r8d, r8d
000015e7	xor	r9d, r9d
000015ea	call	0	# fixup 000015eb REL32 DragQueryFileW
000015ef	cmp	eax, 1
000015f2	jne	70
000015f4	mov	rcx, rsi
000015f7	xor	edx, edx
000015f9	xor	r8d, r8d
000015fc	xor	r9d, r9d
000015ff	call	0	# fixup 00001600 REL32 DragQueryFileW
00001604	test	eax, eax
00001606	je	69
00001608	cmp	eax, 260
0000160d	jae	62
0000160f	mov	edi, eax
00001611	mov	rcx, rsi
00001614	xor	edx, edx
00001616	lea	r8, [rip + 4198848]	# fixup 00001619 REL32 .bss
0000161d	mov	r9d, 260
00001623	call	0	# fixup 00001624 REL32 DragQueryFileW
00001628	cmp	eax, edi
0000162a	jne	33
0000162c	lea	rcx, [rip + 4198848]	# fixup 0000162f REL32 .bss
00001633	call	-4173
00001638	jmp	36
0000163a	mov	edx, 115
0000163f	lea	r8, [rip + 268]	# fixup 00001642 REL32 .rdata
00001646	call	-4366
0000164b	jmp	17
0000164d	mov	edx, 115
00001652	lea	r8, [rip + 165]	# fixup 00001655 REL32 .rdata
00001659	call	-4385
0000165e	mov	rcx, rsi
00001661	call	0	# fixup 00001662 REL32 DragFinish
00001666	jmp	42
00001668	cmp	qword ptr [rip + 4197591], 0	# fixup 0000166b REL32 .bss
00001670	jne	9
00001672	xor	ecx, ecx
00001674	call	0	# fixup 00001675 REL32 PostQuitMessage
00001679	jmp	23
0000167b	mov	edx, 115
00001680	lea	r8, [rip + 1435]	# fixup 00001683 REL32 .rdata
00001687	call	-4431
0000168c	jmp	4
0000168e	xor	eax, eax
00001690	jmp	5
00001692	mov	eax, 1
00001697	add	rsp, 112
0000169b	pop	rdi
0000169c	pop	rsi
0000169d	pop	rbx
0000169e	ret
0000169f	mov	qword ptr [rip + 4197584], rbx	# fixup 000016a2 REL32 .bss
000016a6	call	381
000016ab	mov	rcx, rbx
000016ae	mov	edx, 1
000016b3	call	0	# fixup 000016b4 REL32 DragAcceptFiles
000016b8	mov	rcx, rbx
000016bb	call	0	# fixup 000016bc REL32 GetDC
000016c0	mov	rsi, rax
000016c3	mov	rcx, rax
000016c6	mov	edx, 90
000016cb	call	0	# fixup 000016cc REL32 GetDeviceCaps
000016d0	mov	edi, eax
000016d2	mov	rcx, rbx
000016d5	mov	rdx, rsi
000016d8	call	0	# fixup 000016d9 REL32 ReleaseDC
000016dd	mov	ecx, 4294967286
000016e2	mov	edx, edi
000016e4	mov	r8d, 72
000016ea	call	0	# fixup 000016eb REL32 MulDiv
000016ef	mov	ecx, eax
000016f1	xor	edx, edx
000016f3	xor	r8d, r8d
000016f6	xor	r9d, r9d
000016f9	mov	qword ptr [rsp + 32], 400
00001702	mov	qword ptr [rsp + 40], 0
0000170b	mov	qword ptr [rsp + 48], 0
00001714	mov	qword ptr [rsp + 56], 0
0000171d	mov	qword ptr [rsp + 64], 1
00001726	mov	qword ptr [rsp + 72], 0
0000172f	mov	qword ptr [rsp + 80], 0
00001738	mov	qword ptr [rsp + 88], 0
00001741	mov	qword ptr [rsp + 96], 0
0000174a	lea	rax, [rip + 4312]	# fixup 0000174d REL32 .rdata
00001751	mov	qword ptr [rsp + 104], rax
00001756	call	0	# fixup 00001757 REL32 CreateFontW
0000175b	mov	qword ptr [rip + 11546712], rax	# fixup 0000175e REL32 .bss
00001762	test	rax, rax
00001765	je	31
00001767	mov	rcx, rbx
0000176a	mov	edx, 114
0000176f	mov	r8d, 48
00001775	mov	r9, rax
00001778	mov	qword ptr [rsp + 32], 0
00001781	call	0	# fixup 00001782 REL32 SendDlgItemMessageW
00001786	mov	rcx, rbx
00001789	mov	edx, 114
0000178e	mov	r8d, 197
00001794	mov	r9d, 2097153
0000179a	mov	qword ptr [rsp + 32], 0
000017a3	call	0	# fixup 000017a4 REL32 SendDlgItemMessageW
000017a8	mov	rcx, qword ptr [rip + 4197584]	# fixup 000017ab REL32 .bss
000017af	mov	edx, 105
000017b4	mov	r8d, 1
000017ba	call	0	# fixup 000017bb REL32 CheckDlgButton
000017bf	call	-3756
000017c4	call	-3889
000017c9	cmp	dword ptr [rip + 4206639], 0	# fixup 000017cb REL32 .bss
000017d0	jne	69
000017d2	cmp	dword ptr [rip + 4206611], 1	# fixup 000017d4 REL32 .bss
000017d9	{disp32} je	-589
000017df	mov	edx, 107
000017e4	lea	r8, [rip + 2298]	# fixup 000017e7 REL32 .rdata
000017eb	call	-4787
000017f0	mov	edx, 115
000017f5	lea	r8, [rip + 302]	# fixup 000017f8 REL32 .rdata
000017fc	call	-4804
00001801	mov	edx, 114
00001806	lea	r8, [rip + 402]	# fixup 00001809 REL32 .rdata
0000180d	call	-4821
00001812	{disp32} jmp	-389
00001817	lea	rcx, [rip + 4198848]	# fixup 0000181a REL32 .bss
0000181e	call	-4664
00001823	{disp32} jmp	-406
00001828	push	rsi
00001829	push	rdi
0000182a	push	rbx
0000182b	sub	rsp, 32
0000182f	mov	rcx, qword ptr [rip + 4197584]	# fixup 00001832 REL32 .bss
00001836	lea	rdx, [rip + 11547000]	# fixup 00001839 REL32 .bss
0000183d	call	0	# fixup 0000183e REL32 GetWindowRect
00001842	mov	rcx, qword ptr [rip + 4197584]	# fixup 00001845 REL32 .bss
00001849	lea	rdx, [rip + 11546984]	# fixup 0000184c REL32 .bss
00001850	call	0	# fixup 00001851 REL32 GetClientRect
00001855	lea	rsi, [rip + 4332]	# fixup 00001858 REL32 .rdata
0000185c	lea	rdi, [rip + 11546720]	# fixup 0000185f REL32 .bss
00001863	mov	ebx, 11
00001868	mov	rcx, qword ptr [rip + 4197584]	# fixup 0000186b REL32 .bss
0000186f	mov	edx, dword ptr [rsi]
00001871	call	0	# fixup 00001872 REL32 GetDlgItem
00001876	test	rax, rax
00001879	je	77
0000187b	mov	qword ptr [rdi], rax
0000187e	mov	rcx, rax
00001881	lea	rdx, [rdi + 8]
00001885	call	0	# fixup 00001886 REL32 GetWindowRect
0000188a	test	eax, eax
0000188c	je	58
0000188e	xor	ecx, ecx
00001890	mov	rdx, qword ptr [rip + 4197584]	# fixup 00001893 REL32 .bss
00001897	lea	r8, [rdi + 8]
0000189b	mov	r9d, 2
000018a1	call	0	# fixup 000018a2 REL32 MapWindowPoints
000018a6	mov	eax, dword ptr [rdi + 8]
000018a9	sub	dword ptr [rdi + 16], eax
000018ac	mov	eax, dword ptr [rdi + 12]
000018af	sub	dword ptr [rdi + 20], eax
000018b2	add	rsi, 20
000018b6	add	rdi, 24
000018ba	dec	ebx
000018bc	jne	-86
000018be	mov	dword ptr [rip + 11547012], 1	# fixup 000018c0 REL32 .bss
000018c8	add	rsp, 32
000018cc	pop	rbx
000018cd	pop	rdi
000018ce	pop	rsi
000018cf	ret
000018d0	cmp	dword ptr [rip + 11547015], 0	# fixup 000018d2 REL32 .bss
000018d7	{disp32} je	-591
000018dd	mov	eax, dword ptr [rip + 11547008]	# fixup 000018df REL32 .bss
000018e3	sub	eax, dword ptr [rip + 11547000]	# fixup 000018e5 REL32 .bss
000018e9	mov	dword ptr [r9 + 24], eax
000018ed	mov	eax, dword ptr [rip + 11547012]	# fixup 000018ef REL32 .bss
000018f3	sub	eax, dword ptr [rip + 11547004]	# fixup 000018f5 REL32 .bss
000018f9	mov	dword ptr [r9 + 28], eax
000018fd	{disp32} jmp	-624
00001902	cmp	dword ptr [rip + 11547015], 0	# fixup 00001904 REL32 .bss
00001909	{disp32} je	-641
0000190f	cmp	r8d, 1
00001913	{disp32} je	-651
00001919	movzx	eax, r9w
0000191d	sub	eax, dword ptr [rip + 11546992]	# fixup 0000191f REL32 .bss
00001923	{disp32} js	-667
00001929	mov	dword ptr [rsp + 64], eax
0000192d	shr	r9d, 16
00001931	sub	r9d, dword ptr [rip + 11546996]	# fixup 00001934 REL32 .bss
00001938	{disp32} js	-688
0000193e	mov	dword ptr [rsp + 68], r9d
00001943	lea	rsi, [rip + 4332]	# fixup 00001946 REL32 .rdata
0000194a	lea	rdi, [rip + 11546720]	# fixup 0000194d REL32 .bss
00001951	mov	ebx, 11
00001956	mov	rcx, qword ptr [rdi]
00001959	mov	edx, dword ptr [rsp + 64]
0000195d	imul	edx, dword ptr [rsi + 4]
00001961	add	edx, dword ptr [rdi + 8]
00001964	mov	r8d, dword ptr [rsp + 68]
00001969	imul	r8d, dword ptr [rsi + 8]
0000196e	add	r8d, dword ptr [rdi + 12]
00001972	mov	r9d, dword ptr [rsp + 64]
00001977	imul	r9d, dword ptr [rsi + 12]
0000197c	add	r9d, dword ptr [rdi + 16]
00001980	mov	eax, dword ptr [rsp + 68]
00001984	imul	eax, dword ptr [rsi + 16]
00001988	add	eax, dword ptr [rdi + 20]
0000198b	mov	dword ptr [rsp + 32], eax
0000198f	mov	qword ptr [rsp + 40], 1
00001998	call	0	# fixup 00001999 REL32 MoveWindow
0000199d	add	rsi, 20
000019a1	add	rdi, 24
000019a5	dec	ebx
000019a7	jne	-83
000019a9	{disp32} jmp	-796
000019ae	.nops 1
000019af	.nops 1
000019b0	.nops 1
000019b1	.nops 1
000019b2	.nops 1
000019b3	.nops 1
000019b4	.endcode
000019b4	.payload 00000004 000011d0	# .rdata
000019b4	.quads 0000000000000018 0000000000000000 0000000000000001 0000004c0055004e 004e0041004c0045 004d004f0048005f 0045004c00000045 0050005f004e0041 0000004800540041 006d006100780065 00730065006c0070 0041004c00450000 004f0054005f004e 00480043004c004f 0000004e00490041 004e0041004c0045
00001a34	.quads 005300490044005f 00520041005f0054 0056004900480043 00490044005f0045 b7afe80000000052 b8e4a98be68980e9 e6ac9ce6aab8e480 bbafe8af8fe5ba9c 61656c2e20849ae7 80e3632e8180e36e 6f2e8180e3732e81 626f2e209688e620 b6bbe48796e6206a bee5afb7e88cbcef e491b0e5bba1e984 e420303632208eba
00001ab4	.quads a6ace797ade5aab8 e680b8e4008280e3 bd83e8aa8fe5a1ac b8e4a585e5968be6 e48796e6aab8e480 80e9008280e3b6bb e48796e6a98be689 baa4e79688e6b6bb 86e58e90e58bbee4 e3babbe5849ee68d 9c9ee693bbe78280 87e898ade5a68fe5 e5ae9be7b096e6b3 8db8e48cbcef95bd 8ae5aa87e89abce4 e78ca1e890bfe8a8
00001b34	.quads 849ae79088e69f94 80e38fbae58ba8e7 a5bbe4af8fe50082 6e61654c208ebbe4 e381a0e790bae620 9088e69f94e78180 8180e34320849ae7 88e696bce787b1e6 e687a0e6ae9be796 80bce5b6bbe48796 0a0d8280e38ba7e5 95afe88885e50a0d 6d20899ce69c80e2 e7849ae7206e6961 9d80e28fbae58ba8 87e5b982e78cbcef
00001bb4	.quads e580bce59c80e2bb babbe5849ee68ba7 0a0d8280e39d80e2 aee5babbe5849ee6 ef8e90e59088e68c 99bfe8a89ce58cbc 8de68788e58c87e9 208b9ce7a59fe6a2 81a0e790bae62043 bce787b1e68180e3 e68d8fe58c92e596 8280e396bce787b1 e5a58be80a0d0a0d 9aaee5899ce6aa8f aee58c92e58690e7 e88cbcef89b9e49a
00001c34	.quads 88b6e6968fe5b7af 80e28980e9be8be5 20a58ee6be93e99c 2e6d6172676f7250 80e39d80e2657865 a89ce5a3ade60082 bee888a7e884a2e9 e48796e6a585e593 b8a0e68280e3b6bb bbe5849ee6b9afe5 e58fbce5b996e6ba b982e78cbcef8e90 bce59c80e2bb87e5 e5849ee68ba7e580 8280e39d80e2babb e4bb87e5b982e700
00001cb4	.quads ae92e9898ce6bbb8 9ce59abce48e90e5 e5ae9be7b096e6a8 9dbfe4adb8e495bd bbe49b9be598ade5 e3b6bbe48796e6bd 69440a0d0a0d8280 6a626f2e74636572 2020202020202020 2020202020202020 89e5a585e593bee8 72500a0dac9ce6af 20732e6d6172676f 2020202020202020 2020202020202020 3436646c6569662e
00001d34	.quads e6b5aee697ade520 500a0d96bce787b1 6f2e6d6172676f72 2020202020202020 2020202020202020 e7b096e68d87e920 849ae785a3e884bb 96e687a0e6ae9be7 72500a0db6bbe487 69642e6d6172676f 7478742e6d736173 2020202020202020 80e3bba7e78f81e5 e7a899e5ba9ce681 878ce68eb8e481a0 e60a0d0a0da4bbe4
00001db4	.quads adb8e497bfe5a597 4354414d20849ae7 baa4e7a8a1e82048 9be7aab8e4a4b8e4 e48796e687a0e6ae 97ade59080e9b6bb 87e880b8e4828ae8 af94e6008280e3b4 a1e9ac9ce6818ce6 e8af8fe5ae9be7b9 849ae79f8ee598bf 2034362d36387820 9688e62046464f43 ae9be720464c4520 bbe48796e687a0e6 a097e6008280e3b6
00001e34	.quads a7e884a2e995b3e6 e6a585e593bee888 8280e3b6bbe48796 9fe680a3e6b7afe8 e6968fe5bbafe8a5 9688e69099e9839d 80e9b096e68d87e9 e48796e6a98be689 afe8008280e3b6bb e8b495e68caee5b7 654c208b8ee5a3a7 646c6975422d6e61 bee8b088e5207265 e6849ae7ad9fe783 afb7e8b09ce5ac9c e6008280e384bee5
00001eb4	.quads 80bce595b3e6a097 bbe5849ee68ba7e5 e6b7afe88280e3ba afb7e8a59fe680a3 bae5bf95e984bee5 e593bee88180e3a6 9099e9839de6ba87 6e61654c208c92e5 697542646c656946 80e36578652e646c a89ce5a3ade60082 bcefbabbe5849ee6 e58da8e7b7afe88c a0bde48280e39980 9fe6a5bbe4af8fe5 e5a597e68b9ce7a5
00001f34	.quads 809ce69688e697bf ade6968ce58fb0e5 e3a38fe597aae7a4 bbe5849ee6008280 e5aa9ce69ab0e5ba 8cbcef9088e68cae 90e59088e68caee5 e5a5bbe4af8fe58e 97aae7ad97e9b385 e6008280e3a38fe5 b1a4e5babbe5849e afe88280e3a5b4e8 e68b9ce7a59fe6b7 8cbcef97bfe5a597 9fe680a3e6b6b9e5 e381a0e790bae6a5
00001fb4	.quads 8980e98089e68180 92e5bfbae7afb7e8 e396b5e89dbee48c b6e8b2b7e5008280 e890bfe8ba87e585 b497e9b697e68ca1 bfe5a597e69688e6 ef9099e98ab8e497 a59fe6b7afe88cbc 8de6b2b7e58b9ce7 e8849ae7b78ee895 8280e3ba87e593be e5babbe5849ee600 8280e39088e68cae 9fe6a5bbe4af8fe5 e593bee88b9ce7a5
00002034	.quads b6bbe48796e6ba87 bce59389e69688e6 e395bde5ae9be780 93e9b2b7e5008280 6f725020a58ee6be 6578652e6d617267 bfe8aa9ce68cbcef e58280e38ca1e890 a89ce5a5bbe4af8f 9be7ba87e593bee8 e6adb8e495bde5ae 8280e38b9ce7a59f e897ade59080e900 b9afe5b8a0e6828a 80e387bfe89a80e9 e2a98be68980e982
000020b4	.quads 96bce787b1e69c80 80e29688e69d80e2 e787b1e68d8fe59c a59fe69d80e296bc aee697ade58b9ce7 e4878ce68c92e5b5 97e6008280e3a4bb e5bbafe895b3e6a0 8980e98089e6968f bcefb6bbe48796e6 e680a3e6b7afe88c ba87e593bee8a59f 80e395bde5ae9be7 bbafe8aa8fe50082 80e388a7e884a2e9 e6aebfe481a6e882
00002134	.quads b6bbe48796e6b994 89e6b7afe88cbcef e593bee880bce593 95bde5ae9be7ba87 bce7a89ce5b6b9e5 e4a899e591bee896 98ade5a68fe5adb8 e6aa8fe5008280e3 8d89e5baa4e7be98 80e342694d203120 e59389e6b7afe882 ba87e593bee880bc 9fe695bde5ae9be7 e68caee58b9ce7a5 b6bbe48796e6b495 e5a597e6008280e3
000021b4	.quads bf95e983bee897bf 8fe597aae78cbcef e7be98e6aa8fe5a3 8e90e5809ce6baa4 80e342694d203120 95b3e6a097e60082 9be780bce59389e6 e58280e395bde5ae adb8e48980e9af8f b7e8b996e68bb8e4 e5b6b9e584bee5af 8280e3b688e58da4 e6ae9be78ebbe400 b6bbe48796e687a0 2e209f8ee598bfe8 203436646c656966
00002234	.quads b9e596bce787b1e6 e897ade59080e9b6 b9afe5b8a0e6828a 20a894e7bfbde400 6569662d6e61656c e92077656976646c 662e2084bbe78d87 e6203436646c6569 94e70096bce787b1 e69986e58b89e6a8 98bfe896bce787b1 87e98180e39f8ee5 e6b6b9e584bbe78d ae9be7b9afe5b8a0 bbe48796e687a0e6 e2206e61654c00b6
000022b4	.quads 9286e22043209286 2e74636572694420 209286e2206a626f 3436646c6569662e 6f7250209286e220 20206f2e6d617267 202020b7c2202020 8980e9af8fe52020 5020a58ee6be93e9 652e6d6172676f72 706d617865006578 626f72505c73656c 65006e61656c2e65 5c73656c706d6178 797469746e656449 2d2d006e61656c2e
00002334	.quads 69662d656b6f6d73 6f6d732d2d00656c 610065004c00656b 6d00730041006e00 6c002e0028002000 2c006e0061006500 2c0063002e002000 2c0073002e002000 2c006f002e002000 62006f002e002000 2a00000029006a00 610065006c002e00 2e002a003b006e00 2e002a003b006300 2e002a003b007300 2e002a003b006f00
000023b4	.quads 00006a0062006f00 65006c002e000000 2e0000006e006100 73002e0000006300 00006f002e000000 6a0062006f002e00 0000000000000000
000023ec	.fix64 0000000000000a0b
000023f4	.fix64 0000000000000a17
000023fc	.fix64 0000000000000a1d
00002404	.fix64 0000000000000a23
0000240c	.fix64 0000000000000a29
00002414	.asciz "LeanFieldBuild.exe --via-object-only "
0000243a	.asciz "LeanFieldBuild.exe --via-object "
0000245b	.asciz "LeanFieldBuild.exe --object-only "
0000247d	.asciz "LeanFieldBuild.exe --clang "
00002499	.asciz "LeanFieldBuild.exe --from-c-via-object-only "
000024c6	.asciz "LeanFieldBuild.exe --from-c-via-object "
000024ee	.asciz "LeanFieldBuild.exe --from-c-only "
00002510	.asciz "LeanFieldBuild.exe --from-c "
0000252d	.asciz "LeanFieldBuild.exe --assemble-native-only "
00002558	.asciz "LeanFieldBuild.exe --assemble-native "
0000257e	.asciz "LeanFieldBuild.exe --assemble-only "
000025a2	.asciz "LeanFieldBuild.exe --assemble "
000025c1	.asciz "LeanFieldBuild.exe --inspect "
000025df	.quads 9286e2206e61654c 44209286e2204320 626f2e7463657269 662e209286e2206a e2203436646c6569 72676f7250209286 202020206f2e6d61 2020202020b7c220 9be7b9afe5b8a0e6 e48796e687a0e6ae 206e61654c00b6bb 86e22043209286e2 7463657269442092 9286e2206a626f2e 36646c6569662e20 7250209286e22034
0000265f	.quads 206f2e6d6172676f 676f7250209286e2 006578652e6d6172 9286e2206e61654c 43209286e2204320 87b1e620676e616c 209286e22096bce7 2e6d6172676f7250 b7c220202020206f 8eb8e42020202020 bce7a58ee6b49be7 e7849ae791afe896 8796e687a0e6ae9b afe5b8a0e6b6bbe4 e2206e61654c00b9 9286e22043209286
000026df	.quads e620676e616c4320 86e22096bce787b1 6172676f72502092 209286e2206f2e6d 2e6d6172676f7250 86e2204300657865 7463657269442092 9286e2206a626f2e 36646c6569662e20 7250209286e22034 206f2e6d6172676f 2020b7c220202020 afe5b8a0e6202020 e687a0e6ae9be7b9 204300b6bbe48796 65726944209286e2
0000275f	.quads e2206a626f2e7463 6c6569662e209286 209286e220343664 2e6d6172676f7250 7250209286e2206f 78652e6d6172676f 209286e220430065 b1e620676e616c43 9286e22096bce787 6d6172676f725020 c220202020206f2e b8e42020202020b7 e7a58ee6b49be78e 849ae791afe896bc 96e687a0e6ae9be7 e5b8a0e6b6bbe487
000027df	.quads 9286e2204300b9af e620676e616c4320 86e22096bce787b1 6172676f72502092 209286e2206f2e6d 2e6d6172676f7250 6569662e00657865 9286e2203436646c 69662d6e61656c20 2077656976646c65 676f7250209286e2 2020206f2e6d6172 20202020b7c22020 20809ce9a097e620 8c92e5206e61654c 662e004d564c4c20
0000285f	.quads e2203436646c6569 2d6e61656c209286 656976646c656966 7250209286e22077 206f2e6d6172676f 676f7250209286e2 006578652e6d6172 b1e6206c65746e49 9286e22096bce787 e620676e616c4320 a899e596bce787b1 6f7250209286e220 49006f2e6d617267 87b1e6206c65746e 209286e22096bce7 b1e620676e616c43
000028df	.quads 20a899e596bce787 676f7250209286e2 86e2206f2e6d6172 6172676f72502092 4f43006578652e6d 45209688e6204646 2e209286e220464c 203436646c656966 676f7250209286e2 2020206f2e6d6172 20202020b7c22020 e897ade59080e920 b9afe5b8a0e6828a 88e69f94e7b6b9e5 e7a899e5ba9ce690 958de585b8e681a0
0000295f	.long 00000000
00002963	.byte 00
00002964	.fix64 0000000000000a60
0000296c	.fix64 0000000000000c2b
00002974	.fix64 0000000000000a86
0000297c	.fix64 0000000000000c7e
00002984	.fix64 0000000000000aa7
0000298c	.fix64 0000000000000cc3
00002994	.fix64 0000000000000ac9
0000299c	.fix64 0000000000000d1d
000029a4	.fix64 0000000000000ae5
000029ac	.fix64 0000000000000d57
000029b4	.fix64 0000000000000b12
000029bc	.fix64 0000000000000da1
000029c4	.fix64 0000000000000b3a
000029cc	.fix64 0000000000000ddd
000029d4	.fix64 0000000000000b5c
000029dc	.fix64 0000000000000e2e
000029e4	.fix64 0000000000000b79
000029ec	.fix64 0000000000000e5f
000029f4	.fix64 0000000000000ba4
000029fc	.fix64 0000000000000ea9
00002a04	.fix64 0000000000000bca
00002a0c	.fix64 0000000000000ee3
00002a14	.fix64 0000000000000bee
00002a1c	.fix64 0000000000000f12
00002a24	.fix64 0000000000000c0d
00002a2c	.fix64 0000000000000f51
00002a34	.ascii "0123456789ABCDEF"
00002a44	.quads 6d6172676f72505c 676f72505c00632e 505c00732e6d6172 642e6d6172676f72 78742e6d73617369 0000000000000074
00002a74	.fix64 0000000000001090
00002a7c	.fix64 000000000000109b
00002a84	.fix64 00000000000010a6
00002a8c	.quads 0073006e006f0043 00730061006c006f 0000007500000000 0000000000000001 0000000000000000 0000000000000065 0000000100000000 0000006600000000 0000000000000001 0000000000000000 0000000100000076 0000000000000000 0000007700000000 0000000000000000 0000000000000001 000000000000006b
00002b0c	.zero 00000004
00002b10	.quads 0000000000000001 0000000100000071 0000000000000000 0000007200000000 0000000000000000 0000000100000001 0000000000000073 0000000100000001 0000007800000000 0000000100000000 0000000000000000 0000000000000074 0000000100000001 0000000000000000
00002b80	.zero 00000004
00002b84	.reloc 00000001 00000022 000000a0 REL32	# MultiByteToWideChar
00002b8e	.reloc 00000001 00000035 000000a1 REL32	# SetErrorMode
00002b98	.reloc 00000001 0000003e 0000009b REL32	# .bss
00002ba2	.reloc 00000001 00000049 000000a2 REL32	# GetModuleFileNameW
00002bac	.reloc 00000001 00000057 0000009b REL32	# .bss
00002bb6	.reloc 00000001 00000073 000000a3 REL32	# SetCurrentDirectoryW
00002bc0	.reloc 00000001 0000007e 0000009d REL32	# .rdata
00002bca	.reloc 00000001 00000085 000000a4 REL32	# SetEnvironmentVariableW
00002bd4	.reloc 00000001 0000008c 0000009d REL32	# .rdata
00002bde	.reloc 00000001 00000093 000000a4 REL32	# SetEnvironmentVariableW
00002be8	.reloc 00000001 0000009a 0000009d REL32	# .rdata
00002bf2	.reloc 00000001 000000a1 000000a4 REL32	# SetEnvironmentVariableW
00002bfc	.reloc 00000001 000000a8 0000009d REL32	# .rdata
00002c06	.reloc 00000001 000000af 0000009d REL32	# .rdata
00002c10	.reloc 00000001 000000b4 000000a4 REL32	# SetEnvironmentVariableW
00002c1a	.reloc 00000001 000000c6 0000009b REL32	# .bss
00002c24	.reloc 00000001 000000df 0000009b REL32	# .bss
00002c2e	.reloc 00000001 000000e9 0000009b REL32	# .bss
00002c38	.reloc 00000001 000000f3 0000009b REL32	# .bss
00002c42	.reloc 00000001 000000fd 0000009b REL32	# .bss
00002c4c	.reloc 00000001 00000105 0000009b REL32	# .bss
00002c56	.reloc 00000001 0000011f 0000009b REL32	# .bss
00002c60	.reloc 00000001 0000014d 0000009b REL32	# .bss
00002c6a	.reloc 00000001 00000155 000000a5 REL32	# GetFullPathNameW
00002c74	.reloc 00000001 00000177 0000009b REL32	# .bss
00002c7e	.reloc 00000001 0000017e 0000009b REL32	# .bss
00002c88	.reloc 00000001 00000185 0000009d REL32	# .rdata
00002c92	.reloc 00000001 0000018d 000000a6 REL32	# CreatePipe
00002c9c	.reloc 00000001 0000019c 0000009b REL32	# .bss
00002ca6	.reloc 00000001 000001a9 000000a7 REL32	# SetHandleInformation
00002cb0	.reloc 00000001 000001c0 0000009d REL32	# .rdata
00002cba	.reloc 00000001 000001d2 0000009d REL32	# .rdata
00002cc4	.reloc 00000001 000001f2 000000a8 REL32	# CreateFileW
00002cce	.reloc 00000001 00000203 0000009b REL32	# .bss
00002cd8	.reloc 00000001 00000209 0000009b REL32	# .bss
00002ce2	.reloc 00000001 00000213 0000009b REL32	# .bss
00002cec	.reloc 00000001 0000021e 0000009b REL32	# .bss
00002cf6	.reloc 00000001 00000225 0000009b REL32	# .bss
00002d00	.reloc 00000001 0000022c 0000009b REL32	# .bss
00002d0a	.reloc 00000001 00000233 0000009b REL32	# .bss
00002d14	.reloc 00000001 0000023a 0000009b REL32	# .bss
00002d1e	.reloc 00000001 00000241 0000009b REL32	# .bss
00002d28	.reloc 00000001 00000272 0000009b REL32	# .bss
00002d32	.reloc 00000001 0000027e 0000009b REL32	# .bss
00002d3c	.reloc 00000001 00000288 000000a9 REL32	# CreateProcessW
00002d46	.reloc 00000001 00000293 000000aa REL32	# GetLastError
00002d50	.reloc 00000001 00000299 0000009b REL32	# .bss
00002d5a	.reloc 00000001 000002a5 0000009b REL32	# .bss
00002d64	.reloc 00000001 000002aa 000000ab REL32	# CloseHandle
00002d6e	.reloc 00000001 000002b1 0000009b REL32	# .bss
00002d78	.reloc 00000001 000002b6 000000ab REL32	# CloseHandle
00002d82	.reloc 00000001 000002c5 0000009b REL32	# .bss
00002d8c	.reloc 00000001 000002ca 000000ab REL32	# CloseHandle
00002d96	.reloc 00000001 000002cf 000000ac REL32	# GetTickCount
00002da0	.reloc 00000001 000002d5 0000009b REL32	# .bss
00002daa	.reloc 00000001 000002e0 000000ac REL32	# GetTickCount
00002db4	.reloc 00000001 000002e6 0000009b REL32	# .bss
00002dbe	.reloc 00000001 000002f4 0000009b REL32	# .bss
00002dc8	.reloc 00000001 000002fb 000000ad REL32	# WaitForSingleObject
00002dd2	.reloc 00000001 00000317 0000009b REL32	# .bss
00002ddc	.reloc 00000001 00000326 0000009b REL32	# .bss
00002de6	.reloc 00000001 00000339 000000ae REL32	# PeekNamedPipe
00002df0	.reloc 00000001 00000344 0000009b REL32	# .bss
00002dfa	.reloc 00000001 0000034f 0000009b REL32	# .bss
00002e04	.reloc 00000001 00000366 0000009b REL32	# .bss
00002e0e	.reloc 00000001 00000370 0000009b REL32	# .bss
00002e18	.reloc 00000001 00000377 0000009b REL32	# .bss
00002e22	.reloc 00000001 00000385 000000af REL32	# ReadFile
00002e2c	.reloc 00000001 0000038f 0000009b REL32	# .bss
00002e36	.reloc 00000001 00000395 0000009b REL32	# .bss
00002e40	.reloc 00000001 0000039f 000000aa REL32	# GetLastError
00002e4a	.reloc 00000001 000003af 0000009b REL32	# .bss
00002e54	.reloc 00000001 000003b9 000000ad REL32	# WaitForSingleObject
00002e5e	.reloc 00000001 000003d6 0000009b REL32	# .bss
00002e68	.reloc 00000001 000003dd 0000009b REL32	# .bss
00002e72	.reloc 00000001 000003e2 000000b0 REL32	# GetExitCodeProcess
00002e7c	.reloc 00000001 000003eb 000000aa REL32	# GetLastError
00002e86	.reloc 00000001 000003ff 0000009b REL32	# .bss
00002e90	.reloc 00000001 00000406 0000009b REL32	# .bss
00002e9a	.reloc 00000001 00000410 000000b1 REL32	# TerminateProcess
00002ea4	.reloc 00000001 00000417 0000009b REL32	# .bss
00002eae	.reloc 00000001 00000421 000000ad REL32	# WaitForSingleObject
00002eb8	.reloc 00000001 00000428 0000009b REL32	# .bss
00002ec2	.reloc 00000001 0000042d 000000ab REL32	# CloseHandle
00002ecc	.reloc 00000001 00000434 000000aa REL32	# GetLastError
00002ed6	.reloc 00000001 0000043a 0000009b REL32	# .bss
00002ee0	.reloc 00000001 00000441 0000009b REL32	# .bss
00002eea	.reloc 00000001 00000446 000000ab REL32	# CloseHandle
00002ef4	.reloc 00000001 0000044d 0000009b REL32	# .bss
00002efe	.reloc 00000001 00000452 000000ab REL32	# CloseHandle
00002f08	.reloc 00000001 00000458 0000009b REL32	# .bss
00002f12	.reloc 00000001 0000045f 0000009b REL32	# .bss
00002f1c	.reloc 00000001 00000471 000000aa REL32	# GetLastError
00002f26	.reloc 00000001 00000477 0000009b REL32	# .bss
00002f30	.reloc 00000001 0000047d 0000009b REL32	# .bss
00002f3a	.reloc 00000001 00000497 0000009b REL32	# .bss
00002f44	.reloc 00000001 000004a9 0000009b REL32	# .bss
00002f4e	.reloc 00000001 000004b4 0000009b REL32	# .bss
00002f58	.reloc 00000001 000004b9 000000b2 REL32	# SetDlgItemTextW
00002f62	.reloc 00000001 000004ce 0000009b REL32	# .bss
00002f6c	.reloc 00000001 000004d3 000000b3 REL32	# GetDlgItem
00002f76	.reloc 00000001 000004df 000000b4 REL32	# EnableWindow
00002f80	.reloc 00000001 00000503 000000a5 REL32	# GetFullPathNameW
00002f8a	.reloc 00000001 00000541 0000009b REL32	# .bss
00002f94	.reloc 00000001 00000555 0000009b REL32	# .bss
00002f9e	.reloc 00000001 0000057f 0000009d REL32	# .rdata
00002fa8	.reloc 00000001 0000058b 000000b5 REL32	# lstrcmpiW
00002fb2	.reloc 00000001 000005a3 000000b6 REL32	# GetFileAttributesW
00002fbc	.reloc 00000001 000005c4 0000009b REL32	# .bss
00002fc6	.reloc 00000001 000005cd 0000009b REL32	# .bss
00002fd0	.reloc 00000001 000005df 0000009b REL32	# .bss
00002fda	.reloc 00000001 000005e6 0000009b REL32	# .bss
00002fe4	.reloc 00000001 000005f5 0000009b REL32	# .bss
00002fee	.reloc 00000001 00000601 0000009b REL32	# .bss
00002ff8	.reloc 00000001 00000606 000000b2 REL32	# SetDlgItemTextW
00003002	.reloc 00000001 0000060d 0000009b REL32	# .bss
0000300c	.reloc 00000001 0000061d 000000b7 REL32	# CheckDlgButton
00003016	.reloc 00000001 00000624 0000009b REL32	# .bss
00003020	.reloc 00000001 00000634 000000b7 REL32	# CheckDlgButton
0000302a	.reloc 00000001 00000640 0000009d REL32	# .rdata
00003034	.reloc 00000001 00000658 0000009d REL32	# .rdata
0000303e	.reloc 00000001 0000066b 0000009d REL32	# .rdata
00003048	.reloc 00000001 00000697 0000009d REL32	# .rdata
00003052	.reloc 00000001 000006a8 0000009d REL32	# .rdata
0000305c	.reloc 00000001 000006c0 0000009d REL32	# .rdata
00003066	.reloc 00000001 000006da 0000009b REL32	# .bss
00003070	.reloc 00000001 000006ec 0000009b REL32	# .bss
0000307a	.reloc 00000001 00000702 0000009b REL32	# .bss
00003084	.reloc 00000001 00000713 0000009b REL32	# .bss
0000308e	.reloc 00000001 00000720 0000009b REL32	# .bss
00003098	.reloc 00000001 0000072b 0000009d REL32	# .rdata
000030a2	.reloc 00000001 0000073d 0000009b REL32	# .bss
000030ac	.reloc 00000001 00000759 000000b8 REL32	# GetOpenFileNameW
000030b6	.reloc 00000001 00000764 0000009b REL32	# .bss
000030c0	.reloc 00000001 00000779 0000009b REL32	# .bss
000030ca	.reloc 00000001 00000791 0000009b REL32	# .bss
000030d4	.reloc 00000001 0000079b 000000b9 REL32	# IsDlgButtonChecked
000030de	.reloc 00000001 000007ab 0000009b REL32	# .bss
000030e8	.reloc 00000001 000007b5 000000b9 REL32	# IsDlgButtonChecked
000030f2	.reloc 00000001 000007c2 0000009b REL32	# .bss
000030fc	.reloc 00000001 000007cc 0000009d REL32	# .rdata
00003106	.reloc 00000001 0000081c 0000009b REL32	# .bss
00003110	.reloc 00000001 0000084a 0000009b REL32	# .bss
0000311a	.reloc 00000001 000008c0 0000009d REL32	# .rdata
00003124	.reloc 00000001 000008d1 0000009d REL32	# .rdata
0000312e	.reloc 00000001 000008e2 0000009d REL32	# .rdata
00003138	.reloc 00000001 00000908 0000009b REL32	# .bss
00003142	.reloc 00000001 00000916 0000009b REL32	# .bss
0000314c	.reloc 00000001 0000092d 000000ba REL32	# GetCurrentProcessId
00003156	.reloc 00000001 0000093d 000000ac REL32	# GetTickCount
00003160	.reloc 00000001 0000094e 0000009b REL32	# .bss
0000316a	.reloc 00000001 00000954 0000009b REL32	# .bss
00003174	.reloc 00000001 00000964 0000009b REL32	# .bss
0000317e	.reloc 00000001 0000096b 0000009b REL32	# .bss
00003188	.reloc 00000001 0000097b 0000009b REL32	# .bss
00003192	.reloc 00000001 00000980 000000bb REL32	# lstrlenW
0000319c	.reloc 00000001 0000098e 0000009b REL32	# .bss
000031a6	.reloc 00000001 00000993 000000b6 REL32	# GetFileAttributesW
000031b0	.reloc 00000001 000009e6 000000bc REL32	# WideCharToMultiByte
000031ba	.reloc 00000001 00000a09 0000009b REL32	# .bss
000031c4	.reloc 00000001 00000a16 0000009b REL32	# .bss
000031ce	.reloc 00000001 00000a24 0000009b REL32	# .bss
000031d8	.reloc 00000001 00000a29 000000a3 REL32	# SetCurrentDirectoryW
000031e2	.reloc 00000001 00000a4e 0000009b REL32	# .bss
000031ec	.reloc 00000001 00000a54 0000009b REL32	# .bss
000031f6	.reloc 00000001 00000a5e 0000009d REL32	# .rdata
00003200	.reloc 00000001 00000a69 0000009b REL32	# .bss
0000320a	.reloc 00000001 00000a78 0000009b REL32	# .bss
00003214	.reloc 00000001 00000a8f 0000009b REL32	# .bss
0000321e	.reloc 00000001 00000aa6 0000009b REL32	# .bss
00003228	.reloc 00000001 00000ab2 0000009b REL32	# .bss
00003232	.reloc 00000001 00000ab7 000000b2 REL32	# SetDlgItemTextW
0000323c	.reloc 00000001 00000abd 0000009b REL32	# .bss
00003246	.reloc 00000001 00000ac7 0000009b REL32	# .bss
00003250	.reloc 00000001 00000ad2 0000009b REL32	# .bss
0000325a	.reloc 00000001 00000ae5 000000bd REL32	# SetTimer
00003264	.reloc 00000001 00000b13 000000be REL32	# CreateThread
0000326e	.reloc 00000001 00000b1f 0000009b REL32	# .bss
00003278	.reloc 00000001 00000b8b 0000009d REL32	# .rdata
00003282	.reloc 00000001 00000b99 0000009b REL32	# .bss
0000328c	.reloc 00000001 00000ba3 000000bf REL32	# KillTimer
00003296	.reloc 00000001 00000baf 0000009d REL32	# .rdata
000032a0	.reloc 00000001 00000bba 0000009b REL32	# .bss
000032aa	.reloc 00000001 00000bc7 000000c0 REL32	# PostQuitMessage
000032b4	.reloc 00000001 00000bd5 0000009b REL32	# .bss
000032be	.reloc 00000001 00000be7 0000009b REL32	# .bss
000032c8	.reloc 00000001 00000bf7 000000ad REL32	# WaitForSingleObject
000032d2	.reloc 00000001 00000c04 0000009b REL32	# .bss
000032dc	.reloc 00000001 00000c0a 0000009b REL32	# .bss
000032e6	.reloc 00000001 00000c16 0000009b REL32	# .bss
000032f0	.reloc 00000001 00000c2f 0000009b REL32	# .bss
000032fa	.reloc 00000001 00000c39 000000bf REL32	# KillTimer
00003304	.reloc 00000001 00000c40 0000009b REL32	# .bss
0000330e	.reloc 00000001 00000c45 000000ab REL32	# CloseHandle
00003318	.reloc 00000001 00000c4c 0000009b REL32	# .bss
00003322	.reloc 00000001 00000c7a 0000009b REL32	# .bss
0000332c	.reloc 00000001 00000c87 0000009b REL32	# .bss
00003336	.reloc 00000001 00000c9c 0000009b REL32	# .bss
00003340	.reloc 00000001 00000cb6 0000009b REL32	# .bss
0000334a	.reloc 00000001 00000cc0 0000009b REL32	# .bss
00003354	.reloc 00000001 00000cca 000000b3 REL32	# GetDlgItem
0000335e	.reloc 00000001 00000cd2 000000c1 REL32	# GetWindowTextLengthW
00003368	.reloc 00000001 00000cef 000000c0 REL32	# PostQuitMessage
00003372	.reloc 00000001 00000cfe 0000009b REL32	# .bss
0000337c	.reloc 00000001 00000d09 0000009b REL32	# .bss
00003386	.reloc 00000001 00000d21 0000009d REL32	# .rdata
00003390	.reloc 00000001 00000d34 0000009d REL32	# .rdata
0000339a	.reloc 00000001 00000d4b 0000009d REL32	# .rdata
000033a4	.reloc 00000001 00000d58 0000009b REL32	# .bss
000033ae	.reloc 00000001 00000d67 0000009d REL32	# .rdata
000033b8	.reloc 00000001 00000d74 0000009b REL32	# .bss
000033c2	.reloc 00000001 00000d83 0000009d REL32	# .rdata
000033cc	.reloc 00000001 00000d96 0000009d REL32	# .rdata
000033d6	.reloc 00000001 00000db6 0000009b REL32	# .bss
000033e0	.reloc 00000001 00000dbd 0000009b REL32	# .bss
000033ea	.reloc 00000001 00000dc2 000000c2 REL32	# lstrcpyW
000033f4	.reloc 00000001 00000dc9 0000009b REL32	# .bss
000033fe	.reloc 00000001 00000dce 000000bb REL32	# lstrlenW
00003408	.reloc 00000001 00000dd5 0000009b REL32	# .bss
00003412	.reloc 00000001 00000de0 0000009d REL32	# .rdata
0000341c	.reloc 00000001 00000dfa 0000009b REL32	# .bss
00003426	.reloc 00000001 00000dff 000000b6 REL32	# GetFileAttributesW
00003430	.reloc 00000001 00000e26 0000009b REL32	# .bss
0000343a	.reloc 00000001 00000e2b 000000b6 REL32	# GetFileAttributesW
00003444	.reloc 00000001 00000e77 0000009b REL32	# .bss
0000344e	.reloc 00000001 00000e83 0000009b REL32	# .bss
00003458	.reloc 00000001 00000e9d 000000a0 REL32	# MultiByteToWideChar
00003462	.reloc 00000001 00000ed8 0000009b REL32	# .bss
0000346c	.reloc 00000001 00000ee4 0000009b REL32	# .bss
00003476	.reloc 00000001 00000ee9 000000b2 REL32	# SetDlgItemTextW
00003480	.reloc 00000001 00000efb 0000009b REL32	# .bss
0000348a	.reloc 00000001 00000f02 0000009b REL32	# .bss
00003494	.reloc 00000001 00000f25 0000009b REL32	# .bss
0000349e	.reloc 00000001 00000f44 000000c3 REL32	# SendDlgItemMessageW
000034a8	.reloc 00000001 00000f4b 0000009b REL32	# .bss
000034b2	.reloc 00000001 00000f67 000000c3 REL32	# SendDlgItemMessageW
000034bc	.reloc 00000001 00000f80 0000009b REL32	# .bss
000034c6	.reloc 00000001 00000f87 0000009b REL32	# .bss
000034d0	.reloc 00000001 00000f8c 000000c2 REL32	# lstrcpyW
000034da	.reloc 00000001 00000fae 0000009b REL32	# .bss
000034e4	.reloc 00000001 00000fb9 0000009b REL32	# .bss
000034ee	.reloc 00000001 00000fe7 000000a8 REL32	# CreateFileW
000034f8	.reloc 00000001 00000ffe 0000009b REL32	# .bss
00003502	.reloc 00000001 0000100b 0000009b REL32	# .bss
0000350c	.reloc 00000001 00001019 000000af REL32	# ReadFile
00003516	.reloc 00000001 00001023 000000ab REL32	# CloseHandle
00003520	.reloc 00000001 0000102e 0000009b REL32	# .bss
0000352a	.reloc 00000001 00001044 0000009b REL32	# .bss
00003534	.reloc 00000001 0000104f 0000009b REL32	# .bss
0000353e	.reloc 00000001 00001068 0000009d REL32	# .rdata
00003548	.reloc 00000001 0000107b 0000009d REL32	# .rdata
00003552	.reloc 00000001 0000108e 0000009d REL32	# .rdata
0000355c	.reloc 00000001 0000109b 0000009b REL32	# .bss
00003566	.reloc 00000001 000010ab 0000009d REL32	# .rdata
00003570	.reloc 00000001 000010c3 0000009d REL32	# .rdata
0000357a	.reloc 00000001 000010d6 0000009d REL32	# .rdata
00003584	.reloc 00000001 000010ec 0000009b REL32	# .bss
0000358e	.reloc 00000001 000010f1 000000b6 REL32	# GetFileAttributesW
00003598	.reloc 00000001 00001104 0000009b REL32	# .bss
000035a2	.reloc 00000001 0000110d 0000009b REL32	# .bss
000035ac	.reloc 00000001 00001127 000000c4 REL32	# ShellExecuteW
000035b6	.reloc 00000001 00001139 0000009d REL32	# .rdata
000035c0	.reloc 00000001 00001168 0000009b REL32	# .bss
000035ca	.reloc 00000001 00001171 000000c5 REL32	# GetCommandLineW
000035d4	.reloc 00000001 0000117b 0000009b REL32	# .bss
000035de	.reloc 00000001 00001180 000000c6 REL32	# CommandLineToArgvW
000035e8	.reloc 00000001 00001193 0000009b REL32	# .bss
000035f2	.reloc 00000001 00001199 0000009b REL32	# .bss
000035fc	.reloc 00000001 000011bb 0000009d REL32	# .rdata
00003606	.reloc 00000001 000011cc 0000009b REL32	# .bss
00003610	.reloc 00000001 000011db 0000009b REL32	# .bss
0000361a	.reloc 00000001 000011fa 0000009d REL32	# .rdata
00003624	.reloc 00000001 0000120b 0000009b REL32	# .bss
0000362e	.reloc 00000001 0000121a 0000009b REL32	# .bss
00003638	.reloc 00000001 0000123d 0000009b REL32	# .bss
00003642	.reloc 00000001 00001250 0000009b REL32	# .bss
0000364c	.reloc 00000001 0000125b 0000009b REL32	# .bss
00003656	.reloc 00000001 00001260 000000df REL32	# LocalFree
00003660	.reloc 00000001 00001274 000000c7 REL32	# GetModuleHandleW
0000366a	.reloc 00000001 00001294 000000c8 REL32	# CreateDialogParamW
00003674	.reloc 00000001 000012a3 0000009b REL32	# .bss
0000367e	.reloc 00000001 000012ac 0000009b REL32	# .bss
00003688	.reloc 00000001 000012c1 0000009b REL32	# .bss
00003692	.reloc 00000001 000012cb 000000c9 REL32	# ShowWindow
0000369c	.reloc 00000001 000012d2 0000009b REL32	# .bss
000036a6	.reloc 00000001 000012d7 000000ca REL32	# UpdateWindow
000036b0	.reloc 00000001 000012de 0000009b REL32	# .bss
000036ba	.reloc 00000001 000012eb 000000cb REL32	# GetMessageW
000036c4	.reloc 00000001 000012fc 0000009b REL32	# .bss
000036ce	.reloc 00000001 00001303 0000009b REL32	# .bss
000036d8	.reloc 00000001 00001308 000000cc REL32	# IsDialogMessageW
000036e2	.reloc 00000001 00001313 0000009b REL32	# .bss
000036ec	.reloc 00000001 00001318 000000cd REL32	# TranslateMessage
000036f6	.reloc 00000001 0000131f 0000009b REL32	# .bss
00003700	.reloc 00000001 00001324 000000ce REL32	# DispatchMessageW
0000370a	.reloc 00000001 0000132c 0000009b REL32	# .bss
00003714	.reloc 00000001 00001333 0000009b REL32	# .bss
0000371e	.reloc 00000001 00001338 000000cf REL32	# DestroyWindow
00003728	.reloc 00000001 0000133f 0000009b REL32	# .bss
00003732	.reloc 00000001 00001349 000000d0 REL32	# DeleteObject
0000373c	.reloc 00000001 00001350 000000d1 REL32	# ExitProcess
00003746	.reloc 00000001 00001356 0000009b REL32	# .bss
00003750	.reloc 00000001 00001360 0000009d REL32	# .rdata
0000375a	.reloc 00000001 00001367 0000009b REL32	# .bss
00003764	.reloc 00000001 0000137b 0000009b REL32	# .bss
0000376e	.reloc 00000001 00001389 000000d2 REL32	# MessageBoxW
00003778	.reloc 00000001 00001393 000000d1 REL32	# ExitProcess
00003782	.reloc 00000001 000013f9 0000009b REL32	# .bss
0000378c	.reloc 00000001 00001483 0000009b REL32	# .bss
00003796	.reloc 00000001 00001499 0000009d REL32	# .rdata
000037a0	.reloc 00000001 000014b4 0000009d REL32	# .rdata
000037aa	.reloc 00000001 000014c8 0000009b REL32	# .bss
000037b4	.reloc 00000001 000014d8 000000b7 REL32	# CheckDlgButton
000037be	.reloc 00000001 000014e1 0000009d REL32	# .rdata
000037c8	.reloc 00000001 0000151d 0000009b REL32	# .bss
000037d2	.reloc 00000001 00001537 000000d3 REL32	# DragQueryFileW
000037dc	.reloc 00000001 0000154c 000000d3 REL32	# DragQueryFileW
000037e6	.reloc 00000001 00001565 0000009b REL32	# .bss
000037f0	.reloc 00000001 00001570 000000d3 REL32	# DragQueryFileW
000037fa	.reloc 00000001 0000157b 0000009b REL32	# .bss
00003804	.reloc 00000001 0000158e 0000009d REL32	# .rdata
0000380e	.reloc 00000001 000015a1 0000009d REL32	# .rdata
00003818	.reloc 00000001 000015ae 000000d4 REL32	# DragFinish
00003822	.reloc 00000001 000015b7 0000009b REL32	# .bss
0000382c	.reloc 00000001 000015c1 000000c0 REL32	# PostQuitMessage
00003836	.reloc 00000001 000015cf 0000009d REL32	# .rdata
00003840	.reloc 00000001 000015ee 0000009b REL32	# .bss
0000384a	.reloc 00000001 00001600 000000d5 REL32	# DragAcceptFiles
00003854	.reloc 00000001 00001608 000000d6 REL32	# GetDC
0000385e	.reloc 00000001 00001618 000000d7 REL32	# GetDeviceCaps
00003868	.reloc 00000001 00001625 000000d8 REL32	# ReleaseDC
00003872	.reloc 00000001 00001637 000000d9 REL32	# MulDiv
0000387c	.reloc 00000001 00001699 0000009d REL32	# .rdata
00003886	.reloc 00000001 000016a3 000000da REL32	# CreateFontW
00003890	.reloc 00000001 000016aa 0000009b REL32	# .bss
0000389a	.reloc 00000001 000016ce 000000c3 REL32	# SendDlgItemMessageW
000038a4	.reloc 00000001 000016f0 000000c3 REL32	# SendDlgItemMessageW
000038ae	.reloc 00000001 000016f7 0000009b REL32	# .bss
000038b8	.reloc 00000001 00001707 000000b7 REL32	# CheckDlgButton
000038c2	.reloc 00000001 00001717 0000009b REL32	# .bss
000038cc	.reloc 00000001 00001720 0000009b REL32	# .bss
000038d6	.reloc 00000001 00001733 0000009d REL32	# .rdata
000038e0	.reloc 00000001 00001744 0000009d REL32	# .rdata
000038ea	.reloc 00000001 00001755 0000009d REL32	# .rdata
000038f4	.reloc 00000001 00001766 0000009b REL32	# .bss
000038fe	.reloc 00000001 0000177e 0000009b REL32	# .bss
00003908	.reloc 00000001 00001785 0000009b REL32	# .bss
00003912	.reloc 00000001 0000178a 000000db REL32	# GetWindowRect
0000391c	.reloc 00000001 00001791 0000009b REL32	# .bss
00003926	.reloc 00000001 00001798 0000009b REL32	# .bss
00003930	.reloc 00000001 0000179d 000000dc REL32	# GetClientRect
0000393a	.reloc 00000001 000017a4 0000009d REL32	# .rdata
00003944	.reloc 00000001 000017ab 0000009b REL32	# .bss
0000394e	.reloc 00000001 000017b7 0000009b REL32	# .bss
00003958	.reloc 00000001 000017be 000000b3 REL32	# GetDlgItem
00003962	.reloc 00000001 000017d2 000000db REL32	# GetWindowRect
0000396c	.reloc 00000001 000017df 0000009b REL32	# .bss
00003976	.reloc 00000001 000017ee 000000dd REL32	# MapWindowPoints
00003980	.reloc 00000001 0000180c 0000009b REL32	# .bss
0000398a	.reloc 00000001 0000181e 0000009b REL32	# .bss
00003994	.reloc 00000001 0000182b 0000009b REL32	# .bss
0000399e	.reloc 00000001 00001831 0000009b REL32	# .bss
000039a8	.reloc 00000001 0000183b 0000009b REL32	# .bss
000039b2	.reloc 00000001 00001841 0000009b REL32	# .bss
000039bc	.reloc 00000001 00001850 0000009b REL32	# .bss
000039c6	.reloc 00000001 0000186b 0000009b REL32	# .bss
000039d0	.reloc 00000001 00001880 0000009b REL32	# .bss
000039da	.reloc 00000001 00001892 0000009d REL32	# .rdata
000039e4	.reloc 00000001 00001899 0000009b REL32	# .bss
000039ee	.reloc 00000001 000018e5 000000de REL32	# MoveWindow
000039f8	.reloc 00000004 00000a38 0000009d ADDR64	# .rdata
00003a02	.reloc 00000004 00000a40 0000009d ADDR64	# .rdata
00003a0c	.reloc 00000004 00000a48 0000009d ADDR64	# .rdata
00003a16	.reloc 00000004 00000a50 0000009d ADDR64	# .rdata
00003a20	.reloc 00000004 00000a58 0000009d ADDR64	# .rdata
00003a2a	.reloc 00000004 00000fb0 0000009d ADDR64	# .rdata
00003a34	.reloc 00000004 00000fb8 0000009d ADDR64	# .rdata
00003a3e	.reloc 00000004 00000fc0 0000009d ADDR64	# .rdata
00003a48	.reloc 00000004 00000fc8 0000009d ADDR64	# .rdata
00003a52	.reloc 00000004 00000fd0 0000009d ADDR64	# .rdata
00003a5c	.reloc 00000004 00000fd8 0000009d ADDR64	# .rdata
00003a66	.reloc 00000004 00000fe0 0000009d ADDR64	# .rdata
00003a70	.reloc 00000004 00000fe8 0000009d ADDR64	# .rdata
00003a7a	.reloc 00000004 00000ff0 0000009d ADDR64	# .rdata
00003a84	.reloc 00000004 00000ff8 0000009d ADDR64	# .rdata
00003a8e	.reloc 00000004 00001000 0000009d ADDR64	# .rdata
00003a98	.reloc 00000004 00001008 0000009d ADDR64	# .rdata
00003aa2	.reloc 00000004 00001010 0000009d ADDR64	# .rdata
00003aac	.reloc 00000004 00001018 0000009d ADDR64	# .rdata
00003ab6	.reloc 00000004 00001020 0000009d ADDR64	# .rdata
00003ac0	.reloc 00000004 00001028 0000009d ADDR64	# .rdata
00003aca	.reloc 00000004 00001030 0000009d ADDR64	# .rdata
00003ad4	.reloc 00000004 00001038 0000009d ADDR64	# .rdata
00003ade	.reloc 00000004 00001040 0000009d ADDR64	# .rdata
00003ae8	.reloc 00000004 00001048 0000009d ADDR64	# .rdata
00003af2	.reloc 00000004 00001050 0000009d ADDR64	# .rdata
00003afc	.reloc 00000004 00001058 0000009d ADDR64	# .rdata
00003b06	.reloc 00000004 00001060 0000009d ADDR64	# .rdata
00003b10	.reloc 00000004 00001068 0000009d ADDR64	# .rdata
00003b1a	.reloc 00000004 00001070 0000009d ADDR64	# .rdata
00003b24	.reloc 00000004 00001078 0000009d ADDR64	# .rdata
00003b2e	.reloc 00000004 000010c0 0000009d ADDR64	# .rdata
00003b38	.reloc 00000004 000010c8 0000009d ADDR64	# .rdata
00003b42	.reloc 00000004 000010d0 0000009d ADDR64	# .rdata
00003b4c	.coffsym 00000000 fffe FILE NONE 00000000 01 =.file
00003b5e	.auxfile1 00000001 =fake
00003b70	.coffsym 00000002 ffff STATIC NONE 00000001 00 @00000004	# GUI_DRIVER
00003b82	.coffsym 00000003 ffff STATIC NONE 00000001 00 @0000000f	# FIELD_DRIVER
00003b94	.coffsym 00000004 ffff STATIC NONE 005265c0 00 @0000001c	# WA_TIMEOUT_MS
00003ba6	.coffsym 00000005 ffff STATIC NONE 00400000 00 =WA_CAP
00003bb8	.coffsym 00000006 0003 STATIC NONE 00000000 00 @0000002a	# wa_buffer
00003bca	.coffsym 00000007 0003 STATIC NONE 00400008 00 @00000034	# wa_length
00003bdc	.coffsym 00000008 0003 STATIC NONE 0040000c 00 =wa_error
00003bee	.coffsym 00000009 0003 STATIC NONE 00400010 00 =wa_code
00003c00	.coffsym 0000000a 0003 STATIC NONE 00400014 00 =wa_app
00003c12	.coffsym 0000000b 0003 STATIC NONE 0040021c 00 =wa_path
00003c24	.coffsym 0000000c 0003 STATIC NONE 00400424 00 =wa_cmd
00003c36	.coffsym 0000000d 0003 STATIC NONE 00400c24 00 =wa_stdin
00003c48	.coffsym 0000000e 0003 STATIC NONE 00400c2c 00 @0000003e	# wa_reader
00003c5a	.coffsym 0000000f 0003 STATIC NONE 00400c34 00 @00000048	# wa_writer
00003c6c	.coffsym 00000010 0003 STATIC NONE 00400c3c 00 =wa_info
00003c7e	.coffsym 00000011 0003 STATIC NONE 00400ca4 00 @00000052	# wa_process
00003c90	.coffsym 00000012 0003 STATIC NONE 00400cbc 00 =wa_count
00003ca2	.coffsym 00000013 0003 STATIC NONE 00400cc0 00 =wa_start
00003cb4	.coffsym 00000014 0004 STATIC NONE 00000000 00 @0000005d	# wa_inherit
00003cc6	.coffsym 00000015 0004 STATIC NONE 00000018 00 =wa_nul
00003cd8	.coffsym 00000016 0004 STATIC NONE 00000020 00 =wa_elan
00003cea	.coffsym 00000017 0004 STATIC NONE 00000034 00 @00000068	# wa_lean_path
00003cfc	.coffsym 00000018 0004 STATIC NONE 00000048 00 @00000075	# wa_examples
00003d0e	.coffsym 00000019 0004 STATIC NONE 0000005a 00 =wa_tool
00003d20	.coffsym 0000001a 0004 STATIC NONE 00000078 00 =wa_dist
00003d32	.coffsym 0000001b 0001 LABEL NONE 00000000 00 =wa_wide
00003d44	.coffsym 0000001c 0001 LABEL NONE 0000002b 00 =wa_setup
00003d56	.coffsym 0000001d 0001 LABEL NONE 000000d3 00 =wa_run
00003d68	.coffsym 0000001e ffff STATIC NONE 00100000 00 @00000081	# ST_VIEW_LIMIT
00003d7a	.coffsym 0000001f ffff STATIC NONE 00000065 00 =ST_INPUT
00003d8c	.coffsym 00000020 ffff STATIC NONE 00000066 00 =ST_PICK
00003d9e	.coffsym 00000021 ffff STATIC NONE 00000067 00 @0000008f	# ST_SAMPLE
00003db0	.coffsym 00000022 ffff STATIC NONE 00000068 00 @00000099	# ST_THEORY
00003dc2	.coffsym 00000023 ffff STATIC NONE 00000069 00 @000000a3	# ST_NATIVE
00003dd4	.coffsym 00000024 ffff STATIC NONE 0000006a 00 =ST_LINK
00003de6	.coffsym 00000025 ffff STATIC NONE 0000006b 00 =ST_ROUTE
00003df8	.coffsym 00000026 ffff STATIC NONE 0000006c 00 =ST_BUILD
00003e0a	.coffsym 00000027 ffff STATIC NONE 0000006d 00 =ST_LOG
00003e1c	.coffsym 00000028 ffff STATIC NONE 0000006e 00 =ST_C
00003e2e	.coffsym 00000029 ffff STATIC NONE 0000006f 00 =ST_S
00003e40	.coffsym 0000002a ffff STATIC NONE 00000070 00 =ST_LIST
00003e52	.coffsym 0000002b ffff STATIC NONE 00000071 00 @000000ad	# ST_BROWSE
00003e64	.coffsym 0000002c ffff STATIC NONE 00000072 00 =ST_TEXT
00003e76	.coffsym 0000002d ffff STATIC NONE 00000073 00 =ST_NOTE
00003e88	.coffsym 0000002e ffff STATIC NONE 00000074 00 @000000b7	# ST_OUTPUT
00003e9a	.coffsym 0000002f ffff STATIC NONE 00000021 00 =ST_TIMER
00003eac	.coffsym 00000030 0003 STATIC NONE 00400cd0 00 =st_hwnd
00003ebe	.coffsym 00000031 0003 STATIC NONE 00400cd8 00 @000000c1	# st_worker
00003ed0	.coffsym 00000032 0003 STATIC NONE 00400ce0 00 =st_args
00003ee2	.coffsym 00000033 0003 STATIC NONE 00400ce8 00 =st_msg
00003ef4	.coffsym 00000034 0003 STATIC NONE 00400d18 00 =st_open
00003f06	.coffsym 00000035 0003 STATIC NONE 00400db0 00 =st_src
00003f18	.coffsym 00000036 0003 STATIC NONE 00400fb8 00 =st_dest
00003f2a	.coffsym 00000037 0003 STATIC NONE 004011c0 00 @000000cb	# st_candidate
00003f3c	.coffsym 00000038 0003 STATIC NONE 004013c8 00 @000000d8	# st_absolute
00003f4e	.coffsym 00000039 0003 STATIC NONE 004015d0 00 =st_item
00003f60	.coffsym 0000003a 0003 STATIC NONE 00401810 00 =st_u16
00003f72	.coffsym 0000003b 0003 STATIC NONE 00402010 00 =st_cmd
00003f84	.coffsym 0000003c 0003 STATIC NONE 00403010 00 =st_argc
00003f96	.coffsym 0000003d 0003 STATIC NONE 00403014 00 @000000e4	# st_hidden
00003fa8	.coffsym 0000003e 0003 STATIC NONE 00403018 00 =st_kind
00003fba	.coffsym 0000003f 0003 STATIC NONE 0040301c 00 =st_mode
00003fcc	.coffsym 00000040 0003 STATIC NONE 00403020 00 =st_seq
00003fde	.coffsym 00000041 0003 STATIC NONE 00403024 00 =st_last
00003ff0	.coffsym 00000042 0003 STATIC NONE 00403028 00 =st_built
00004002	.coffsym 00000043 0003 STATIC NONE 0040302c 00 @000000ee	# st_test_mode
00004014	.coffsym 00000044 0003 STATIC NONE 00403030 00 @000000fb	# st_preselect
00004026	.coffsym 00000045 0003 STATIC NONE 00403034 00 =st_count
00004038	.coffsym 00000046 0003 STATIC NONE 00403038 00 @00000108	# st_filedata
0000404a	.coffsym 00000047 0003 STATIC NONE 0050303c 00 @00000114	# st_display
0000405c	.coffsym 00000048 0004 STATIC NONE 000000a4 00 =st_empty
0000406e	.coffsym 00000049 0004 STATIC NONE 000000a5 00 @0000011f	# st_invalid
00004080	.coffsym 0000004a 0004 STATIC NONE 0000010c 00 @0000012a	# st_multiple
00004092	.coffsym 0000004b 0004 STATIC NONE 0000012e 00 @00000136	# st_initial
000040a4	.coffsym 0000004c 0004 STATIC NONE 00000192 00 =st_intro
000040b6	.coffsym 0000004d 0004 STATIC NONE 000002aa 00 @00000141	# st_selected
000040c8	.coffsym 0000004e 0004 STATIC NONE 000002f9 00 @0000014d	# st_object_info
000040da	.coffsym 0000004f 0004 STATIC NONE 0000043d 00 @0000015c	# st_object_note
000040ec	.coffsym 00000050 0004 STATIC NONE 0000047d 00 @0000016b	# st_input_bad
000040fe	.coffsym 00000051 0004 STATIC NONE 000004c6 00 @00000178	# st_setup_bad
00004110	.coffsym 00000052 0004 STATIC NONE 000004ff 00 @00000185	# st_start_bad
00004122	.coffsym 00000053 0004 STATIC NONE 00000552 00 @00000192	# st_inflight
00004134	.coffsym 00000054 0004 STATIC NONE 0000059b 00 =st_busy
00004146	.coffsym 00000055 0004 STATIC NONE 000005cf 00 =st_fail
00004158	.coffsym 00000056 0004 STATIC NONE 0000061b 00 @0000019e	# st_timeout
0000416a	.coffsym 00000057 0004 STATIC NONE 00000661 00 @000001a9	# st_success
0000417c	.coffsym 00000058 0004 STATIC NONE 0000069b 00 @000001b4	# st_success_exe
0000418e	.coffsym 00000059 0004 STATIC NONE 000006e1 00 @000001c3	# st_checked
000041a0	.coffsym 0000005a 0004 STATIC NONE 00000736 00 @000001ce	# st_no_view
000041b2	.coffsym 0000005b 0004 STATIC NONE 0000076a 00 @000001d9	# st_view_note
000041c4	.coffsym 0000005c 0004 STATIC NONE 000007bc 00 @000001e6	# st_truncated
000041d6	.coffsym 0000005d 0004 STATIC NONE 000007fc 00 @000001f3	# st_long_log
000041e8	.coffsym 0000005e 0004 STATIC NONE 0000082a 00 @000001ff	# st_folder_bad
000041fa	.coffsym 0000005f 0004 STATIC NONE 00000861 00 @0000020d	# st_chk_src
0000420c	.coffsym 00000060 0004 STATIC NONE 00000899 00 @00000218	# st_chk_asm
0000421e	.coffsym 00000061 0004 STATIC NONE 000008c6 00 @00000223	# st_chk_obj
00004230	.coffsym 00000062 0004 STATIC NONE 000008fa 00 @0000022e	# st_default
00004242	.coffsym 00000063 0004 STATIC NONE 00000953 00 =st_probe
00004254	.coffsym 00000064 0004 STATIC NONE 00000967 00 @00000239	# st_identity
00004266	.coffsym 00000065 0004 STATIC NONE 0000097e 00 @00000245	# st_smoke_file
00004278	.coffsym 00000066 0004 STATIC NONE 0000098b 00 =st_smoke
0000428a	.coffsym 00000067 0004 STATIC NONE 00000993 00 @00000253	# st_filter
0000429c	.coffsym 00000068 0004 STATIC NONE 00000a0b 00 @0000025d	# st_lean_ext
000042ae	.coffsym 00000069 0004 STATIC NONE 00000a17 00 =st_c_ext
000042c0	.coffsym 0000006a 0004 STATIC NONE 00000a1d 00 =st_s_ext
000042d2	.coffsym 0000006b 0004 STATIC NONE 00000a23 00 =st_o_ext
000042e4	.coffsym 0000006c 0004 STATIC NONE 00000a29 00 @00000269	# st_obj_ext
000042f6	.coffsym 0000006d 0004 STATIC NONE 00000a38 00 @00000274	# st_extensions
00004308	.coffsym 0000006e 0004 STATIC NONE 00000a60 00 @00000282	# st_switch_0
0000431a	.coffsym 0000006f 0004 STATIC NONE 00000a86 00 @0000028e	# st_switch_1
0000432c	.coffsym 00000070 0004 STATIC NONE 00000aa7 00 @0000029a	# st_switch_2
0000433e	.coffsym 00000071 0004 STATIC NONE 00000ac9 00 @000002a6	# st_switch_3
00004350	.coffsym 00000072 0004 STATIC NONE 00000ae5 00 @000002b2	# st_switch_4
00004362	.coffsym 00000073 0004 STATIC NONE 00000b12 00 @000002be	# st_switch_5
00004374	.coffsym 00000074 0004 STATIC NONE 00000b3a 00 @000002ca	# st_switch_6
00004386	.coffsym 00000075 0004 STATIC NONE 00000b5c 00 @000002d6	# st_switch_7
00004398	.coffsym 00000076 0004 STATIC NONE 00000b79 00 @000002e2	# st_switch_8
000043aa	.coffsym 00000077 0004 STATIC NONE 00000ba4 00 @000002ee	# st_switch_9
000043bc	.coffsym 00000078 0004 STATIC NONE 00000bca 00 @000002fa	# st_switch_10
000043ce	.coffsym 00000079 0004 STATIC NONE 00000bee 00 @00000307	# st_switch_11
000043e0	.coffsym 0000007a 0004 STATIC NONE 00000c0d 00 @00000314	# st_switch_12
000043f2	.coffsym 0000007b 0004 STATIC NONE 00000c2b 00 @00000321	# st_route_0
00004404	.coffsym 0000007c 0004 STATIC NONE 00000c7e 00 @0000032c	# st_route_1
00004416	.coffsym 0000007d 0004 STATIC NONE 00000cc3 00 @00000337	# st_route_2
00004428	.coffsym 0000007e 0004 STATIC NONE 00000d1d 00 @00000342	# st_route_3
0000443a	.coffsym 0000007f 0004 STATIC NONE 00000d57 00 @0000034d	# st_route_4
0000444c	.coffsym 00000080 0004 STATIC NONE 00000da1 00 @00000358	# st_route_5
0000445e	.coffsym 00000081 0004 STATIC NONE 00000ddd 00 @00000363	# st_route_6
00004470	.coffsym 00000082 0004 STATIC NONE 00000e2e 00 @0000036e	# st_route_7
00004482	.coffsym 00000083 0004 STATIC NONE 00000e5f 00 @00000379	# st_route_8
00004494	.coffsym 00000084 0004 STATIC NONE 00000ea9 00 @00000384	# st_route_9
000044a6	.coffsym 00000085 0004 STATIC NONE 00000ee3 00 @0000038f	# st_route_10
000044b8	.coffsym 00000086 0004 STATIC NONE 00000f12 00 @0000039b	# st_route_11
000044ca	.coffsym 00000087 0004 STATIC NONE 00000f51 00 @000003a7	# st_route_12
000044dc	.coffsym 00000088 0004 STATIC NONE 00000fb0 00 =st_steps
000044ee	.coffsym 00000089 0004 STATIC NONE 00001080 00 @000003b3	# st_digits
00004500	.coffsym 0000008a 0004 STATIC NONE 00001090 00 @000003bd	# st_name_c
00004512	.coffsym 0000008b 0004 STATIC NONE 0000109b 00 @000003c7	# st_name_s
00004524	.coffsym 0000008c 0004 STATIC NONE 000010a6 00 @000003d1	# st_name_list
00004536	.coffsym 0000008d 0004 STATIC NONE 000010c0 00 @000003de	# st_view_names
00004548	.coffsym 0000008e 0003 STATIC NONE 00903050 00 =st_flat
0000455a	.coffsym 0000008f 0003 STATIC NONE 00b03058 00 =st_font
0000456c	.coffsym 00000090 0004 STATIC NONE 000010d8 00 @000003ec	# st_consolas
0000457e	.coffsym 00000091 0004 STATIC NONE 000010ec 00 @000003f8	# st_anchors
00004590	.coffsym 00000092 ffff STATIC NONE 0000000b 00 @00000403	# ST_ANCHORS
000045a2	.coffsym 00000093 0003 STATIC NONE 00b03060 00 @0000040e	# st_bounds
000045b4	.coffsym 00000094 0003 STATIC NONE 00b03168 00 @00000418	# st_client
000045c6	.coffsym 00000095 0003 STATIC NONE 00b03178 00 @00000422	# st_minimum
000045d8	.coffsym 00000096 0003 STATIC NONE 00b03188 00 =st_ready
000045ea	.coffsym 00000097 0001 STATIC NONE 00000000 01 =.text
000045fc	.auxsect 00000098 000018fa 0172 0000 00000000 0000 NONE 0000
0000460e	.coffsym 00000099 0002 STATIC NONE 00000000 01 =.data
00004620	.auxsect 0000009a 00000000 0000 0000 00000000 0000 NONE 0000
00004632	.coffsym 0000009b 0003 STATIC NONE 00000000 01 =.bss
00004644	.auxsect 0000009c 00b0318c 0000 0000 00000000 0000 NONE 0000
00004656	.coffsym 0000009d 0004 STATIC NONE 00000000 01 =.rdata
00004668	.auxsect 0000009e 000011c8 0022 0000 00000000 0000 NONE 0000
0000467a	.coffsym 0000009f 0001 EXTERNAL NONE 0000115d 00 @0000042d	# win_start
0000468c	.coffsym 000000a0 0000 EXTERNAL NONE 00000000 00 @00000437	# MultiByteToWideChar
0000469e	.coffsym 000000a1 0000 EXTERNAL NONE 00000000 00 @0000044b	# SetErrorMode
000046b0	.coffsym 000000a2 0000 EXTERNAL NONE 00000000 00 @00000458	# GetModuleFileNameW
000046c2	.coffsym 000000a3 0000 EXTERNAL NONE 00000000 00 @0000046b	# SetCurrentDirectoryW
000046d4	.coffsym 000000a4 0000 EXTERNAL NONE 00000000 00 @00000480	# SetEnvironmentVariableW
000046e6	.coffsym 000000a5 0000 EXTERNAL NONE 00000000 00 @00000498	# GetFullPathNameW
000046f8	.coffsym 000000a6 0000 EXTERNAL NONE 00000000 00 @000004a9	# CreatePipe
0000470a	.coffsym 000000a7 0000 EXTERNAL NONE 00000000 00 @000004b4	# SetHandleInformation
0000471c	.coffsym 000000a8 0000 EXTERNAL NONE 00000000 00 @000004c9	# CreateFileW
0000472e	.coffsym 000000a9 0000 EXTERNAL NONE 00000000 00 @000004d5	# CreateProcessW
00004740	.coffsym 000000aa 0000 EXTERNAL NONE 00000000 00 @000004e4	# GetLastError
00004752	.coffsym 000000ab 0000 EXTERNAL NONE 00000000 00 @000004f1	# CloseHandle
00004764	.coffsym 000000ac 0000 EXTERNAL NONE 00000000 00 @000004fd	# GetTickCount
00004776	.coffsym 000000ad 0000 EXTERNAL NONE 00000000 00 @0000050a	# WaitForSingleObject
00004788	.coffsym 000000ae 0000 EXTERNAL NONE 00000000 00 @0000051e	# PeekNamedPipe
0000479a	.coffsym 000000af 0000 EXTERNAL NONE 00000000 00 =ReadFile
000047ac	.coffsym 000000b0 0000 EXTERNAL NONE 00000000 00 @0000052c	# GetExitCodeProcess
000047be	.coffsym 000000b1 0000 EXTERNAL NONE 00000000 00 @0000053f	# TerminateProcess
000047d0	.coffsym 000000b2 0000 EXTERNAL NONE 00000000 00 @00000550	# SetDlgItemTextW
000047e2	.coffsym 000000b3 0000 EXTERNAL NONE 00000000 00 @00000560	# GetDlgItem
000047f4	.coffsym 000000b4 0000 EXTERNAL NONE 00000000 00 @0000056b	# EnableWindow
00004806	.coffsym 000000b5 0000 EXTERNAL NONE 00000000 00 @00000578	# lstrcmpiW
00004818	.coffsym 000000b6 0000 EXTERNAL NONE 00000000 00 @00000582	# GetFileAttributesW
0000482a	.coffsym 000000b7 0000 EXTERNAL NONE 00000000 00 @00000595	# CheckDlgButton
0000483c	.coffsym 000000b8 0000 EXTERNAL NONE 00000000 00 @000005a4	# GetOpenFileNameW
0000484e	.coffsym 000000b9 0000 EXTERNAL NONE 00000000 00 @000005b5	# IsDlgButtonChecked
00004860	.coffsym 000000ba 0000 EXTERNAL NONE 00000000 00 @000005c8	# GetCurrentProcessId
00004872	.coffsym 000000bb 0000 EXTERNAL NONE 00000000 00 =lstrlenW
00004884	.coffsym 000000bc 0000 EXTERNAL NONE 00000000 00 @000005dc	# WideCharToMultiByte
00004896	.coffsym 000000bd 0000 EXTERNAL NONE 00000000 00 =SetTimer
000048a8	.coffsym 000000be 0000 EXTERNAL NONE 00000000 00 @000005f0	# CreateThread
000048ba	.coffsym 000000bf 0000 EXTERNAL NONE 00000000 00 @000005fd	# KillTimer
000048cc	.coffsym 000000c0 0000 EXTERNAL NONE 00000000 00 @00000607	# PostQuitMessage
000048de	.coffsym 000000c1 0000 EXTERNAL NONE 00000000 00 @00000617	# GetWindowTextLengthW
000048f0	.coffsym 000000c2 0000 EXTERNAL NONE 00000000 00 =lstrcpyW
00004902	.coffsym 000000c3 0000 EXTERNAL NONE 00000000 00 @0000062c	# SendDlgItemMessageW
00004914	.coffsym 000000c4 0000 EXTERNAL NONE 00000000 00 @00000640	# ShellExecuteW
00004926	.coffsym 000000c5 0000 EXTERNAL NONE 00000000 00 @0000064e	# GetCommandLineW
00004938	.coffsym 000000c6 0000 EXTERNAL NONE 00000000 00 @0000065e	# CommandLineToArgvW
0000494a	.coffsym 000000c7 0000 EXTERNAL NONE 00000000 00 @00000671	# GetModuleHandleW
0000495c	.coffsym 000000c8 0000 EXTERNAL NONE 00000000 00 @00000682	# CreateDialogParamW
0000496e	.coffsym 000000c9 0000 EXTERNAL NONE 00000000 00 @00000695	# ShowWindow
00004980	.coffsym 000000ca 0000 EXTERNAL NONE 00000000 00 @000006a0	# UpdateWindow
00004992	.coffsym 000000cb 0000 EXTERNAL NONE 00000000 00 @000006ad	# GetMessageW
000049a4	.coffsym 000000cc 0000 EXTERNAL NONE 00000000 00 @000006b9	# IsDialogMessageW
000049b6	.coffsym 000000cd 0000 EXTERNAL NONE 00000000 00 @000006ca	# TranslateMessage
000049c8	.coffsym 000000ce 0000 EXTERNAL NONE 00000000 00 @000006db	# DispatchMessageW
000049da	.coffsym 000000cf 0000 EXTERNAL NONE 00000000 00 @000006ec	# DestroyWindow
000049ec	.coffsym 000000d0 0000 EXTERNAL NONE 00000000 00 @000006fa	# DeleteObject
000049fe	.coffsym 000000d1 0000 EXTERNAL NONE 00000000 00 @00000707	# ExitProcess
00004a10	.coffsym 000000d2 0000 EXTERNAL NONE 00000000 00 @00000713	# MessageBoxW
00004a22	.coffsym 000000d3 0000 EXTERNAL NONE 00000000 00 @0000071f	# DragQueryFileW
00004a34	.coffsym 000000d4 0000 EXTERNAL NONE 00000000 00 @0000072e	# DragFinish
00004a46	.coffsym 000000d5 0000 EXTERNAL NONE 00000000 00 @00000739	# DragAcceptFiles
00004a58	.coffsym 000000d6 0000 EXTERNAL NONE 00000000 00 =GetDC
00004a6a	.coffsym 000000d7 0000 EXTERNAL NONE 00000000 00 @00000749	# GetDeviceCaps
00004a7c	.coffsym 000000d8 0000 EXTERNAL NONE 00000000 00 @00000757	# ReleaseDC
00004a8e	.coffsym 000000d9 0000 EXTERNAL NONE 00000000 00 =MulDiv
00004aa0	.coffsym 000000da 0000 EXTERNAL NONE 00000000 00 @00000761	# CreateFontW
00004ab2	.coffsym 000000db 0000 EXTERNAL NONE 00000000 00 @0000076d	# GetWindowRect
00004ac4	.coffsym 000000dc 0000 EXTERNAL NONE 00000000 00 @0000077b	# GetClientRect
00004ad6	.coffsym 000000dd 0000 EXTERNAL NONE 00000000 00 @00000789	# MapWindowPoints
00004ae8	.coffsym 000000de 0000 EXTERNAL NONE 00000000 00 @00000799	# MoveWindow
00004afa	.coffsym 000000df 0000 EXTERNAL NONE 00000000 00 @000007a4	# LocalFree
00004b0c	.strsize 000007ae
00004b10	.str 00000004 "GUI_DRIVER"
00004b1b	.str 0000000f "FIELD_DRIVER"
00004b28	.str 0000001c "WA_TIMEOUT_MS"
00004b36	.str 0000002a "wa_buffer"
00004b40	.str 00000034 "wa_length"
00004b4a	.str 0000003e "wa_reader"
00004b54	.str 00000048 "wa_writer"
00004b5e	.str 00000052 "wa_process"
00004b69	.str 0000005d "wa_inherit"
00004b74	.str 00000068 "wa_lean_path"
00004b81	.str 00000075 "wa_examples"
00004b8d	.str 00000081 "ST_VIEW_LIMIT"
00004b9b	.str 0000008f "ST_SAMPLE"
00004ba5	.str 00000099 "ST_THEORY"
00004baf	.str 000000a3 "ST_NATIVE"
00004bb9	.str 000000ad "ST_BROWSE"
00004bc3	.str 000000b7 "ST_OUTPUT"
00004bcd	.str 000000c1 "st_worker"
00004bd7	.str 000000cb "st_candidate"
00004be4	.str 000000d8 "st_absolute"
00004bf0	.str 000000e4 "st_hidden"
00004bfa	.str 000000ee "st_test_mode"
00004c07	.str 000000fb "st_preselect"
00004c14	.str 00000108 "st_filedata"
00004c20	.str 00000114 "st_display"
00004c2b	.str 0000011f "st_invalid"
00004c36	.str 0000012a "st_multiple"
00004c42	.str 00000136 "st_initial"
00004c4d	.str 00000141 "st_selected"
00004c59	.str 0000014d "st_object_info"
00004c68	.str 0000015c "st_object_note"
00004c77	.str 0000016b "st_input_bad"
00004c84	.str 00000178 "st_setup_bad"
00004c91	.str 00000185 "st_start_bad"
00004c9e	.str 00000192 "st_inflight"
00004caa	.str 0000019e "st_timeout"
00004cb5	.str 000001a9 "st_success"
00004cc0	.str 000001b4 "st_success_exe"
00004ccf	.str 000001c3 "st_checked"
00004cda	.str 000001ce "st_no_view"
00004ce5	.str 000001d9 "st_view_note"
00004cf2	.str 000001e6 "st_truncated"
00004cff	.str 000001f3 "st_long_log"
00004d0b	.str 000001ff "st_folder_bad"
00004d19	.str 0000020d "st_chk_src"
00004d24	.str 00000218 "st_chk_asm"
00004d2f	.str 00000223 "st_chk_obj"
00004d3a	.str 0000022e "st_default"
00004d45	.str 00000239 "st_identity"
00004d51	.str 00000245 "st_smoke_file"
00004d5f	.str 00000253 "st_filter"
00004d69	.str 0000025d "st_lean_ext"
00004d75	.str 00000269 "st_obj_ext"
00004d80	.str 00000274 "st_extensions"
00004d8e	.str 00000282 "st_switch_0"
00004d9a	.str 0000028e "st_switch_1"
00004da6	.str 0000029a "st_switch_2"
00004db2	.str 000002a6 "st_switch_3"
00004dbe	.str 000002b2 "st_switch_4"
00004dca	.str 000002be "st_switch_5"
00004dd6	.str 000002ca "st_switch_6"
00004de2	.str 000002d6 "st_switch_7"
00004dee	.str 000002e2 "st_switch_8"
00004dfa	.str 000002ee "st_switch_9"
00004e06	.str 000002fa "st_switch_10"
00004e13	.str 00000307 "st_switch_11"
00004e20	.str 00000314 "st_switch_12"
00004e2d	.str 00000321 "st_route_0"
00004e38	.str 0000032c "st_route_1"
00004e43	.str 00000337 "st_route_2"
00004e4e	.str 00000342 "st_route_3"
00004e59	.str 0000034d "st_route_4"
00004e64	.str 00000358 "st_route_5"
00004e6f	.str 00000363 "st_route_6"
00004e7a	.str 0000036e "st_route_7"
00004e85	.str 00000379 "st_route_8"
00004e90	.str 00000384 "st_route_9"
00004e9b	.str 0000038f "st_route_10"
00004ea7	.str 0000039b "st_route_11"
00004eb3	.str 000003a7 "st_route_12"
00004ebf	.str 000003b3 "st_digits"
00004ec9	.str 000003bd "st_name_c"
00004ed3	.str 000003c7 "st_name_s"
00004edd	.str 000003d1 "st_name_list"
00004eea	.str 000003de "st_view_names"
00004ef8	.str 000003ec "st_consolas"
00004f04	.str 000003f8 "st_anchors"
00004f0f	.str 00000403 "ST_ANCHORS"
00004f1a	.str 0000040e "st_bounds"
00004f24	.str 00000418 "st_client"
00004f2e	.str 00000422 "st_minimum"
00004f39	.str 0000042d "win_start"
00004f43	.str 00000437 "MultiByteToWideChar"
00004f57	.str 0000044b "SetErrorMode"
00004f64	.str 00000458 "GetModuleFileNameW"
00004f77	.str 0000046b "SetCurrentDirectoryW"
00004f8c	.str 00000480 "SetEnvironmentVariableW"
00004fa4	.str 00000498 "GetFullPathNameW"
00004fb5	.str 000004a9 "CreatePipe"
00004fc0	.str 000004b4 "SetHandleInformation"
00004fd5	.str 000004c9 "CreateFileW"
00004fe1	.str 000004d5 "CreateProcessW"
00004ff0	.str 000004e4 "GetLastError"
00004ffd	.str 000004f1 "CloseHandle"
00005009	.str 000004fd "GetTickCount"
00005016	.str 0000050a "WaitForSingleObject"
0000502a	.str 0000051e "PeekNamedPipe"
00005038	.str 0000052c "GetExitCodeProcess"
0000504b	.str 0000053f "TerminateProcess"
0000505c	.str 00000550 "SetDlgItemTextW"
0000506c	.str 00000560 "GetDlgItem"
00005077	.str 0000056b "EnableWindow"
00005084	.str 00000578 "lstrcmpiW"
0000508e	.str 00000582 "GetFileAttributesW"
000050a1	.str 00000595 "CheckDlgButton"
000050b0	.str 000005a4 "GetOpenFileNameW"
000050c1	.str 000005b5 "IsDlgButtonChecked"
000050d4	.str 000005c8 "GetCurrentProcessId"
000050e8	.str 000005dc "WideCharToMultiByte"
000050fc	.str 000005f0 "CreateThread"
00005109	.str 000005fd "KillTimer"
00005113	.str 00000607 "PostQuitMessage"
00005123	.str 00000617 "GetWindowTextLengthW"
00005138	.str 0000062c "SendDlgItemMessageW"
0000514c	.str 00000640 "ShellExecuteW"
0000515a	.str 0000064e "GetCommandLineW"
0000516a	.str 0000065e "CommandLineToArgvW"
0000517d	.str 00000671 "GetModuleHandleW"
0000518e	.str 00000682 "CreateDialogParamW"
000051a1	.str 00000695 "ShowWindow"
000051ac	.str 000006a0 "UpdateWindow"
000051b9	.str 000006ad "GetMessageW"
000051c5	.str 000006b9 "IsDialogMessageW"
000051d6	.str 000006ca "TranslateMessage"
000051e7	.str 000006db "DispatchMessageW"
000051f8	.str 000006ec "DestroyWindow"
00005206	.str 000006fa "DeleteObject"
00005213	.str 00000707 "ExitProcess"
0000521f	.str 00000713 "MessageBoxW"
0000522b	.str 0000071f "DragQueryFileW"
0000523a	.str 0000072e "DragFinish"
00005245	.str 00000739 "DragAcceptFiles"
00005255	.str 00000749 "GetDeviceCaps"
00005263	.str 00000757 "ReleaseDC"
0000526d	.str 00000761 "CreateFontW"
00005279	.str 0000076d "GetWindowRect"
00005287	.str 0000077b "GetClientRect"
00005295	.str 00000789 "MapWindowPoints"
000052a5	.str 00000799 "MoveWindow"
000052b0	.str 000007a4 "LocalFree"
000052ba	.end
