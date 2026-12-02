# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "catalog_layout.inc"
.include "olean_layout.inc"

.equ CACHE_PATH, 0
.equ CACHE_HASH, 8
.equ CACHE_VIEW, 16
.equ CACHE_AGE, CACHE_VIEW + VIEW_BYTES
.equ CACHE_PAGES, CACHE_AGE + 8
.equ CACHE_BYTES, CACHE_PAGES + 8
.equ CACHE_MAX_MODULES, 64
.equ CACHE_IMAGE_LIMIT, 64 * 1024 * 1024
.section .rodata
.Lstdin0: .asciz "--stdin0"
.Lbuild: .asciz "build"
.Llookup: .asciz "lookup"
.Lterm: .asciz "term"
.Ldecide: .asciz "decide-prop"
.Lcertify: .asciz "certify-prop"
.Lreplay: .asciz "replay"
.Lterms: .asciz "terms"
.Lstats: .asciz "stats"
.Lusage: .asciz "usage: mathlib-catalog build INDEX ARCHIVE...\n       mathlib-catalog lookup INDEX NAME...\n       mathlib-catalog term INDEX THEOREM\n       mathlib-catalog terms INDEX THEOREM...\n       mathlib-catalog replay INDEX THEOREM...\n       mathlib-catalog decide-prop INDEX THEOREM...\n       mathlib-catalog certify-prop INDEX THEOREM\n       mathlib-catalog stats INDEX\n       mathlib-catalog --stdin0 {lookup|terms|replay|decide-prop} INDEX\ncache slots: MATHLIB_CATALOG_CACHE_MODULES=1..64 (default 2)\n"
.Lcache_env: .asciz "MATHLIB_CATALOG_CACHE_MODULES="
.Lcache_config_error: .asciz "mathlib-catalog: MATHLIB_CATALOG_CACHE_MODULES must be decimal 1..64\n"
.Lbuild_error: .asciz "mathlib-catalog: cannot create or replace index: "
.Larchive_error: .asciz "mathlib-catalog: unreadable or invalid module archive: "
.Lindex_error: .asciz "mathlib-catalog: invalid or unreadable index: "
.Lname_error: .asciz "mathlib-catalog: invalid qualified name: "
.Lchanged: .asciz "mathlib-catalog: archive differs from indexed snapshot: "
.Lnot_theorem: .asciz "mathlib-catalog: declaration is not a theorem: "
.Lterm_error: .asciz "mathlib-catalog: cannot read indexed theorem: "
.Linput_error: .asciz "mathlib-catalog: failed to read standard input\n"
.Lunfinished: .asciz "mathlib-catalog: missing final NUL on standard input\n"
.Lout_error: .asciz "mathlib-catalog: failed to write output\n"
.Lalloc_error: .asciz "mathlib-catalog: cannot allocate query workspace\n"
.Ltabs: .ascii "\t\n"
.Ldigits: .ascii "0123456789abcdef"
.Lstat_modules: .asciz "archives\t"
.Lstat_records: .asciz "declarations\t"
.Lstat_skipped: .asciz "unqueryable\t"
.Lmissing: .asciz "missing\t"
.balign 4
.Llabels: .long .Laxiom-.Llabels,.Ldef-.Llabels,.Lthm-.Llabels,.Lopaque-.Llabels
          .long .Lquot-.Llabels,.Lind-.Llabels,.Lctor-.Llabels,.Lrec-.Llabels
.Laxiom: .asciz "axiom\t"
.Ldef: .asciz "definition\t"
.Lthm: .asciz "theorem\t"
.Lopaque: .asciz "opaque\t"
.Lquot: .asciz "quotient\t"
.Lind: .asciz "inductive\t"
.Lctor: .asciz "constructor\t"
.Lrec: .asciz "recursor\t"
.bss
.balign 8
.Lcat: .skip V_BYTES
.Lmapping: .skip 8
.Lsize: .skip 8
.Lenvp: .skip 8
.Lstream_name: .skip 8
.Lstreaming: .skip 8
.Lquery: .skip A_BYTES
.Lshort_key: .skip 2048
.Lpath: .skip 8
.Lpathlen: .skip 8
.Lhash: .skip 8
.Lordinal: .skip 8
.Lresident: .skip CACHE_MAX_MODULES * CACHE_BYTES
.Lcache_count: .skip 8
.Limage_total: .skip 8
.Lactive: .skip 8
.Lresult: .skip RESULT_BYTES
.Lused: .skip 8
.Lbuffer: .skip 8192
.text
.globl _start
.type _start, @function
_start:
    mov rbp, rsp
    mov r13, [rbp]
    cmp r13, 3
    jb .Lbad_usage
    lea rax, [rbp+r13*8+16]           # envp follows the original argv
    mov [rip+.Lenvp], rax
    mov rdi, [rbp+16]
    lea rsi, [rip+.Lstdin0]
    call .Leq
    test eax, eax
    jz .Larg_command
    cmp r13, 4
    jne .Lbad_usage
    mov qword ptr [rip+.Lstreaming], 1
    add rbp, 8                        # same command and index offsets below
    jmp .Lbatch_command
.Larg_command:
    mov rdi, [rbp+16]
    lea rsi, [rip+.Lbuild]
    call .Leq
    test eax, eax
    jz .Lread
    mov rsi, [rbp]
    sub rsi, 3
    jz .Lbad_usage
    mov rdi, [rbp+24]
    lea rdx, [rbp+32]
    call catalog_build
    test eax, eax
    jz .Lsuccess
    cmp eax, -2
    je .Lbad_archive
    mov rbx, [rbp+24]
    lea rdi, [rip+.Lbuild_error]
    jmp .Ldiagnose
.Lbad_archive:
    mov rbx, rdx
    lea rdi, [rip+.Larchive_error]
    jmp .Ldiagnose
.Lread:
    mov rdi, [rbp+16]
    lea rsi, [rip+.Lstats]
    call .Leq
    mov r15d, 2
    test eax, eax
    jz .Ltryterm
    cmp qword ptr [rbp], 3
    jne .Lbad_usage
    jmp .Lopen
.Ltryterm:
    mov rdi, [rbp+16]
    lea rsi, [rip+.Lterm]
    call .Leq
    mov r15d, 1
    test eax, eax
    jz .Ltrycertify
    cmp qword ptr [rbp], 4
    jne .Lbad_usage
    jmp .Lopen
.Ltrycertify:
    mov rdi, [rbp+16]
    lea rsi, [rip+.Lcertify]
    call .Leq
    mov r15d, 6
    test eax, eax
    jz .Ltryterms
    cmp qword ptr [rbp], 4
    jne .Lbad_usage
    jmp .Lopen
.Ltryterms:
    cmp qword ptr [rbp], 4
    jb .Lbad_usage
.Lbatch_command:
    mov rdi, [rbp+16]
    lea rsi, [rip+.Lterms]
    call .Leq
    mov r15d, 3
    test eax, eax
    jnz .Lopen
    mov rdi, [rbp+16]
    lea rsi, [rip+.Lreplay]
    call .Leq
    mov r15d, 4
    test eax, eax
    jnz .Lopen
    mov rdi, [rbp+16]
    lea rsi, [rip+.Ldecide]
    call .Leq
    mov r15d, 5
    test eax, eax
    jnz .Lopen
    mov rdi, [rbp+16]
    lea rsi, [rip+.Llookup]
    call .Leq
    test eax, eax
    jz .Lbad_usage
    xor r15d, r15d
.Lopen:
    cmp r15d, 1
    je .Lconfigure_cache
    cmp r15d, 3
    jb .Lopen_index
.Lconfigure_cache:
    call .Lcache_configure
    test eax, eax
    jz .Lopen_index
    lea rdi, [rip+.Lcache_config_error]
    jmp .Lfatal
.Lopen_index:
    mov rdi, [rbp+24]
    lea rsi, [rip+.Lmapping]
    lea rdx, [rip+.Lsize]
    call mathlib_ltar_map
    test eax, eax
    jnz .Lbad_index
    mov rdi, [rip+.Lmapping]
    mov rsi, [rip+.Lsize]
    lea rdx, [rip+.Lcat]
    call catalog_view
    test eax, eax
    jnz .Lbad_index
    cmp r15d, 2
    je .Lshow_stats
    xor r14d, r14d                   # exit 1 if any name missing
    cmp qword ptr [rip+.Lstreaming], 0
    jne .Lstream_next
    sub r13, 3
    lea r12, [rbp+32]
.Lnext:
    # Common names fit in the static buffer and need one parse. Reuse larger
    # storage for the rest of the batch after the first exceptionally long key.
    mov rbx, [rip+.Lquery+A_DATA]
    mov rdx, [rip+.Lquery+A_CAP]
    test rbx, rbx
    jnz .Lencode
    lea rbx, [rip+.Lshort_key]
    mov edx, 2048
.Lencode:
    mov rdi, [r12]
    mov rsi, rbx
    call catalog_key_query
    cmp rax, -2
    jne .Lencoded
    mov rdi, [r12]
    xor esi, esi
    xor edx, edx
    call catalog_key_query
    test rax, rax
    jle .Lbad_name
    mov qword ptr [rip+.Lquery+A_USED], 0
    lea rdi, [rip+.Lquery]
    mov rsi, rax
    call catalog_extend
    test rax, rax
    jz .Lnomem
    mov rbx, rax
    mov rdx, [rip+.Lquery+A_CAP]
    jmp .Lencode
.Lencoded:
    test rax, rax
    jle .Lbad_name
    lea rdi, [rip+.Lcat]
    mov rsi, rbx
    mov rdx, rax
    call catalog_find
    test eax, eax
    js .Lbad_index
    jz .Lnotfound
    mov [rip+.Lpath], rdx
    mov [rip+.Lpathlen], rcx
    mov [rip+.Lhash], r9
    mov [rip+.Lordinal], r10
    test r15d, r15d
    jnz .Lread_term
    lea rdi, [rip+.Llabels]
    movsxd rax, dword ptr [rdi+r8*4]
    add rdi, rax
    call .Lstring
    mov rdi, [r12]
    call .Lstring
    lea rdi, [rip+.Ltabs]
    mov esi, 1
    call .Lput
    mov rdi, [rip+.Lpath]
    mov rsi, [rip+.Lpathlen]
    call .Lescape
    jmp .Lrow_end
.Lnotfound:
    mov r14d, 1
    cmp r15d, 6
    je .Ladvance
    lea rdi, [rip+.Lmissing]
    call .Lstring
    mov rdi, [r12]
    call .Lstring
.Lrow_end:
    call .Lnewline
.Ladvance:
    cmp qword ptr [rip+.Lstreaming], 0
    jne .Lstream_next
    add r12, 8
    dec r13
    jnz .Lnext
    jmp .Lqueries_done
.Lstream_next:
    call catalog_input_next
    test rax, rax
    js .Lstream_error
    jz .Lqueries_done
    lea r12, [rip+.Lstream_name]
    mov [r12], rax
    jmp .Lnext
.Lstream_error:
    lea rdi, [rip+.Linput_error]
    cmp rax, -1
    je .Lstream_report
    lea rdi, [rip+.Lunfinished]
    cmp rax, -2
    je .Lstream_report
    lea rdi, [rip+.Lalloc_error]
.Lstream_report:
    call .Lflush                      # publish results for preceding records
    jmp .Lfatal
.Lqueries_done:
    call .Lflush
    mov edi, r14d
    jmp .Lexit
.Lread_term:
    cmp r8d, 2
    jne .Lbad_term_kind
    call .Lcache_module
    mov rbx, [rip+.Lpath]
    cmp eax, -1
    je .Lopen_error
    cmp eax, -2
    je .Lstale
    mov rdi, [rip+.Lactive]
    add rdi, CACHE_VIEW
    mov rsi, [r12]
    lea rdx, [rip+.Lresult]
    mov rcx, [rip+.Lordinal]
    call mathlib_olean_lookup_ordinal
    cmp eax, 1
    jne .Lbroken_term
    cmp qword ptr [rip+.Lresult+RESULT_KIND], 2
    jne .Lbroken_term
    cmp r15d, 6
    je .Lcertify_term
    cmp r15d, 4
    jae .Lreplay_term
    cmp r15d, 3
    jne .Ldump
    lea rdi, [rip+.Lthm]
    call .Lstring
    mov rdi, [r12]
    call .Lstring
    call .Lnewline
    call .Lflush                      # graph writer sends rows directly
.Ldump:
    mov rdi, [rip+.Lactive]
    add rdi, CACHE_VIEW
    mov rsi, [rip+.Lresult+RESULT_TYPE]
    mov rdx, [rip+.Lresult+RESULT_PROOF]
    call mathlib_olean_dump_term
    test eax, eax
    jz .Ladvance
    cmp eax, -2
    je .Loutput_error
    jmp .Lbroken_term
.Lreplay_term:
    mov rdi, [rip+.Lactive]
    add rdi, CACHE_VIEW
    mov rsi, [rip+.Lresult+RESULT_TYPE]
    mov rdx, [rip+.Lresult+RESULT_PROOF]
    cmp r15d, 4
    jne .Ldecide_term
    mov rcx, [rip+.Lresult+RESULT_RECORD]
    call mathlib_replay_classify_decl
    jmp .Lclassification
.Ldecide_term:
    call mathlib_decide_classify
.Lclassification:
    test eax, eax
    js .Lbroken_term
    jnz .Lreplay_print
    mov r14d, 1
.Lreplay_print:
    mov rdi, rdx
    mov esi, ecx
    call .Lput
    mov rdi, [r12]
    call .Lstring
    jmp .Lrow_end
.Lcertify_term:
    mov rdi, [rip+.Lactive]
    add rdi, CACHE_VIEW
    mov rsi, [rip+.Lresult+RESULT_TYPE]
    call mathlib_certify_prop
    test eax, eax
    js .Loutput_error
    jnz .Ladvance
    mov r14d, 1
    jmp .Ladvance
.Lbroken_term:
    mov rbx, [r12]
    lea rdi, [rip+.Lterm_error]
    jmp .Ldiagnose
.Lopen_error:
    lea rdi, [rip+.Larchive_error]
    jmp .Ldiagnose
.Lstale:
    lea rdi, [rip+.Lchanged]
    jmp .Ldiagnose
.Lbad_term_kind:
    mov rbx, [r12]
    lea rdi, [rip+.Lnot_theorem]
    jmp .Ldiagnose
.Lshow_stats:
    mov rbx, [rip+.Lcat+V_HEADER]
    lea rdi, [rip+.Lstat_modules]
    call .Lstring
    mov rax, [rbx+H_MODULES]
    call .Lprint_count
    lea rdi, [rip+.Lstat_records]
    call .Lstring
    mov rax, [rbx+H_RECORDS]
    call .Lprint_count
    lea rdi, [rip+.Lstat_skipped]
    call .Lstring
    mov rax, [rbx+H_SKIPPED]
    call .Lprint_count
    call .Lflush
.Lsuccess:
    xor edi, edi
.Lexit:
    mov eax, 60
    syscall
.Lbad_index:
    mov rbx, [rbp+24]
    lea rdi, [rip+.Lindex_error]
    jmp .Ldiagnose
.Lbad_name:
    mov rbx, [r12]
    lea rdi, [rip+.Lname_error]
.Ldiagnose:
    call .Lflush
    call .Lstderr
    mov rdi, rbx
    call .Lstderr
    lea rsi, [rip+.Ltabs+1]
    mov edx, 1
    mov edi, 2
    call catalog_write
    jmp .Lerror_exit
.Lbad_usage:
    lea rdi, [rip+.Lusage]
    jmp .Lfatal
.Lnomem:
    lea rdi, [rip+.Lalloc_error]
    jmp .Lfatal
.Loutput_error:
    lea rdi, [rip+.Lout_error]
.Lfatal:
    call .Lstderr
.Lerror_exit:
    mov edi, 2
    jmp .Lexit

# Read only the theorem reader's setting from the initial process environment.
# Unset or empty uses two slots; decimal 1..64 opts into other associativity.
.Lcache_configure:
    mov qword ptr [rip+.Lcache_count], 2
    mov r8, [rip+.Lenvp]
.Lcache_env_next:
    mov rdi, [r8]
    test rdi, rdi
    jz .Lcache_config_ok
    add r8, 8
    lea rsi, [rip+.Lcache_env]
.Lcache_env_compare:
    mov al, [rsi]
    test al, al
    jz .Lcache_env_value
    cmp al, [rdi]
    jne .Lcache_env_next
    inc rsi
    inc rdi
    jmp .Lcache_env_compare
.Lcache_env_value:
    cmp byte ptr [rdi], 0
    je .Lcache_config_ok
    xor edx, edx
.Lcache_env_digit:
    movzx eax, byte ptr [rdi]
    test al, al
    jz .Lcache_env_end
    sub eax, '0'
    cmp eax, 9
    ja .Lcache_config_bad
    imul edx, edx, 10
    add edx, eax
    cmp edx, CACHE_MAX_MODULES
    ja .Lcache_config_bad
    inc rdi
    jmp .Lcache_env_digit
.Lcache_env_end:
    test edx, edx
    jz .Lcache_config_bad
    mov [rip+.Lcache_count], rdx
.Lcache_config_ok:
    xor eax, eax
    ret
.Lcache_config_bad:
    mov eax, -1
    ret

# Configurable LRU keyed by stable module paths inside the mapped catalog.
# Age zero is newest. Promotions retain ranks 0..count-1 without a timestamp
# that could overflow. Views and their archive hashes remain process snapshots.
.Lcache_module:
    push rbx
    lea rbx, [rip+.Lresident]
    mov rax, [rip+.Lpath]
    mov rcx, [rip+.Lcache_count]
    xor r8d, r8d                     # first unused slot
.Lcache_scan:
    cmp [rbx+CACHE_PATH], rax
    je .Lcache_hit
    cmp qword ptr [rbx+CACHE_PATH], 0
    jne .Lcache_scan_next
    test r8, r8
    cmovz r8, rbx
.Lcache_scan_next:
    add rbx, CACHE_BYTES
    dec rcx
    jnz .Lcache_scan
    mov rbx, r8
    test rbx, rbx
    jnz .Lcache_load
    call .Lcache_oldest
    mov rbx, rdi
.Lcache_load:
    mov [rip+.Lactive], rbx
    mov rdi, rbx
    call .Lcache_forget
    # An oversized previous image is retained alone. Release it before the
    # next decode, including when the configured cache has unused slots.
    cmp qword ptr [rip+.Limage_total], CACHE_IMAGE_LIMIT
    jbe .Lcache_decode
    call .Lcache_oldest
    call .Lcache_forget
.Lcache_decode:
    mov rdi, [rip+.Lpath]
    lea rsi, [rbx+CACHE_VIEW]
    lea rdx, [rbx+CACHE_HASH]
    call catalog_open_module
    test eax, eax
    jnz .Lcache_return
    mov rax, [rbx+CACHE_HASH]
    cmp rax, [rip+.Lhash]
    jne .Lcache_stale
    # lgz_decode drops unused output capacity before returning the image.
    mov rax, [rbx+CACHE_VIEW+VIEW_SIZE]
    add rax, 4095
    jc .Lcache_bad_size
    and rax, -4096
    mov [rbx+CACHE_PAGES], rax
.Lcache_budget:
    cmp qword ptr [rip+.Limage_total], 0
    je .Lcache_insert
    mov rax, [rbx+CACHE_PAGES]
    add rax, [rip+.Limage_total]
    jc .Lcache_trim
    cmp rax, CACHE_IMAGE_LIMIT
    jbe .Lcache_insert
.Lcache_trim:
    call .Lcache_oldest
    call .Lcache_forget
    jmp .Lcache_budget
.Lcache_insert:
    mov rax, [rbx+CACHE_PAGES]
    add [rip+.Limage_total], rax
    mov rax, [rip+.Lpath]
    mov [rbx+CACHE_PATH], rax
    mov qword ptr [rbx+CACHE_AGE], CACHE_MAX_MODULES
    jmp .Lcache_promote
.Lcache_hit:
    mov [rip+.Lactive], rbx
    mov rax, [rbx+CACHE_HASH]
    cmp rax, [rip+.Lhash]
    jne .Lcache_stale
.Lcache_promote:
    mov rax, [rbx+CACHE_AGE]
    lea rdi, [rip+.Lresident]
    mov rcx, [rip+.Lcache_count]
.Lcache_rank:
    cmp qword ptr [rdi+CACHE_PATH], 0
    je .Lcache_rank_next
    cmp [rdi+CACHE_AGE], rax
    jae .Lcache_rank_next
    inc qword ptr [rdi+CACHE_AGE]
.Lcache_rank_next:
    add rdi, CACHE_BYTES
    dec rcx
    jnz .Lcache_rank
    mov qword ptr [rbx+CACHE_AGE], 0
    xor eax, eax
.Lcache_return:
    pop rbx
    ret
.Lcache_stale:
    mov eax, -2
    jmp .Lcache_return
.Lcache_bad_size:
    mov rdi, rbx
    call .Lcache_forget
    mov eax, -1
    jmp .Lcache_return

# Return the oldest occupied slot in rdi. Call only when an entry is present.
.Lcache_oldest:
    lea r8, [rip+.Lresident]
    mov rcx, [rip+.Lcache_count]
    xor edi, edi
    xor eax, eax
.Lcache_oldest_next:
    cmp qword ptr [r8+CACHE_PATH], 0
    je .Lcache_oldest_advance
    test rdi, rdi
    jz .Lcache_older
    cmp [r8+CACHE_AGE], rax
    jbe .Lcache_oldest_advance
.Lcache_older:
    mov rdi, r8
    mov rax, [r8+CACHE_AGE]
.Lcache_oldest_advance:
    add r8, CACHE_BYTES
    dec rcx
    jnz .Lcache_oldest_next
    ret

# Release and clear one slot, preserving the active slot in rbx. A new image
# has no CACHE_PATH until publication, so it has not joined the byte total.
.Lcache_forget:
    push rdi
    cmp qword ptr [rdi+CACHE_PATH], 0
    je .Lcache_unmap
    mov rax, [rdi+CACHE_PAGES]
    sub [rip+.Limage_total], rax
.Lcache_unmap:
    mov rsi, [rdi+CACHE_VIEW+VIEW_SIZE]
    test rsi, rsi
    jz .Lcache_clear
    mov rdi, [rdi+CACHE_VIEW+VIEW_MAPPING]
    mov eax, 11
    syscall
.Lcache_clear:
    pop rdi
    xor eax, eax
    mov ecx, CACHE_BYTES / 8
    rep stosq
    ret

.Leq:
    mov al, [rdi]
    inc rdi
    cmp al, [rsi]
    jne .Lneq
    inc rsi
    test al, al
    jnz .Leq
    mov eax, 1
    ret
.Lneq:
    xor eax, eax
    ret
.Llen:
    mov rax, rdi
.Lstrlen:
    cmp byte ptr [rax], 0
    je .Llength
    inc rax
    jmp .Lstrlen
.Llength:
    sub rax, rdi
    ret
.Lstderr:
    call .Llen
    mov rdx, rax
    mov rsi, rdi
    mov edi, 2
    jmp catalog_write
.Lstring:
    call .Llen
    mov rsi, rax
    jmp .Lput
.Lprint_count:
    sub rsp, 40
    lea rdi, [rsp+40]
    mov r8d, 10
.Ldigit:
    xor edx, edx
    div r8
    add dl, '0'
    dec rdi
    mov [rdi], dl
    test rax, rax
    jnz .Ldigit
    lea rsi, [rsp+40]
    sub rsi, rdi
    call .Lput
    add rsp, 40
.Lnewline:
    lea rdi, [rip+.Ltabs+1]
    mov esi, 1
.Lput:
    # Append (rdi,rsi); output is buffered across names.
    test rsi, rsi
    jz .Lput_done
    mov r9, [rip+.Lused]
    mov ecx, 8192
    sub rcx, r9
    jnz .Lcopy
    push rdi
    push rsi
    call .Lflush
    pop rsi
    pop rdi
    jmp .Lput
.Lcopy:
    cmp rcx, rsi
    cmova rcx, rsi
    add [rip+.Lused], rcx
    lea rax, [rip+.Lbuffer]
    mov r8, rsi
    sub r8, rcx
    mov rsi, rdi
    lea rdi, [rax+r9]
    rep movsb
    mov rdi, rsi
    mov rsi, r8
    jmp .Lput
.Lput_done:
    ret
.Lflush:
    push rdi
    mov edi, 1
    lea rsi, [rip+.Lbuffer]
    mov rdx, [rip+.Lused]
    call catalog_write
    pop rdi
    test eax, eax
    jnz .Loutput_error
    mov qword ptr [rip+.Lused], 0
    ret

# Escape control bytes and backslashes in an archive path printed as TSV.
.Lescape:
    push rbx
    push r12
    push r13
    sub rsp, 16
    mov rbx, rdi
    mov r12, rdi
    lea r13, [rdi+rsi]
.Lescscan:
    cmp rbx, r13
    je .Lesclast
    movzx eax, byte ptr [rbx]
    cmp al, 32
    jb .Lescape_one
    cmp al, 127
    je .Lescape_one
    cmp al, 92
    je .Lescape_one
    inc rbx
    jmp .Lescscan
.Lescape_one:
    mov rdi, r12
    mov rsi, rbx
    sub rsi, r12
    call .Lput
    movzx eax, byte ptr [rbx]
    mov edx, eax
    shr eax, 4
    and edx, 15
    lea rdi, [rip+.Ldigits]
    mov al, [rdi+rax]
    mov dl, [rdi+rdx]
    mov word ptr [rsp], 0x785c
    mov [rsp+2], al
    mov [rsp+3], dl
    mov rdi, rsp
    mov esi, 4
    call .Lput
    inc rbx
    mov r12, rbx
    jmp .Lescscan
.Lesclast:
    mov rdi, r12
    mov rsi, rbx
    sub rsi, r12
    call .Lput
    add rsp, 16
    pop r13
    pop r12
    pop rbx
    ret
.size _start, .-_start
.section .note.GNU-stack,"",@progbits
