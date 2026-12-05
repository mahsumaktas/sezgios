// Single-core, shared-address-space experiment. EL0 is a stackless assembly
// client. Its ABI defines x0 as result and all caller-saved registers as scratch.
.text
.global svc_enter
.type svc_enter, %function
svc_enter:
    mrs x1, CurrentEL
    cmp x1, #4
    b.ne svc_fail
    msr tpidr_el1, x0
    adr x1, .Lvectors
    msr vbar_el1, x1
    isb
    adr x1, .Luser
    msr elr_el1, x1
    mov x1, #0x3c0 // EL0t, DAIF masked
    msr spsr_el1, x1
    eret

.Luser:
    mov x0, #99
    mov x1, #100
    svc #0
    cmn x0, #38
    b.ne .Lbad
    mov x0, #2
    mov x1, #9
    svc #0
    cmp x0, #19
    b.ne .Lbad
    mov x0, #1
    mov x1, #7
    svc #0
    cmn x0, #13
    b.ne .Lbad
    mov x0, #2
    mov x1, #5
    svc #0
    cmp x0, #24
    b.ne .Lbad
    mov x0, #1
    svc #1
.Lbad:
    mov x0, #0
    svc #1
    b .Lbad

.balign 2048
.Lvectors:
    .rept 8
        b svc_fail
        .balign 128
    .endr
    b .Llower_sync // VBAR_EL1 + 0x400: lower EL, AArch64 synchronous
    .balign 128
    .rept 7
        b svc_fail
        .balign 128
    .endr

.Llower_sync:
    mrs x3, spsr_el1
    tst x3, #0x1f // EL0t in AArch64 state
    b.ne svc_fail
    mrs x3, esr_el1
    ubfx x4, x3, #26, #6
    cmp x4, #0x15 // SVC64 exception class
    b.ne svc_fail
    and x3, x3, #0xffff
    cbz x3, .Ldispatch
    cmp x3, #1
    b.ne svc_fail
    mrs x1, tpidr_el1
    b svc_complete

.Ldispatch:
    mrs x2, tpidr_el1
    bl svc_request
    eret
