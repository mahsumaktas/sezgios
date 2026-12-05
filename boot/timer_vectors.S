// EL1h, soft-float only. TPIDR_EL1 holds the invocation record while Rust
// workers freely use their stacks and all general-purpose registers.
.text
.equ SAMPLE, 0
.equ PERIOD, 8
.equ CURRENT, 24
.equ SLOTS, 32
.equ SAVED_VBAR, 48
.equ SAVED_ELR, 56
.equ SAVED_SPSR, 64
.equ SAVED_TPIDR, 72
.equ RECORD, 80
.equ FRAME, 272
.equ STACK_SIZE, 2048

.global timer_switch
.type timer_switch, %function
timer_switch:
    sub sp, sp, #112
    stp x18, x19, [sp, #0]
    stp x20, x21, [sp, #16]
    stp x22, x23, [sp, #32]
    stp x24, x25, [sp, #48]
    stp x26, x27, [sp, #64]
    stp x28, x29, [sp, #80]
    str x30, [sp, #96]
    sub sp, sp, #RECORD
    mov x19, sp
    stp x0, x1, [x19, #SAMPLE]
    mrs x3, cntpct_el0
    add x2, x2, x3
    str xzr, [x19, #CURRENT]
    mrs x3, vbar_el1
    mrs x4, elr_el1
    stp x3, x4, [x19, #SAVED_VBAR]
    mrs x3, spsr_el1
    str x3, [x19, #SAVED_SPSR]
    mrs x3, tpidr_el1
    str x3, [x19, #SAVED_TPIDR]
    msr tpidr_el1, x19

    // The 16 KiB kernel stack supplies two aligned, 2 KiB worker stacks.
    sub sp, sp, #(2 * STACK_SIZE)
    sub x4, x19, #STACK_SIZE
    sub x4, x4, #FRAME
    str x4, [x19, #(SLOTS + 8)]
    // Build B's initial frame. A starts directly via ERET.
    mov x5, x4
    mov x6, #(FRAME / 16)
.Lclear:
    stp xzr, xzr, [x5], #16
    subs x6, x6, #1
    b.ne .Lclear
    stp x0, x2, [x4] // B starts with (&counters, deadline) as its Rust arguments.
    adr x5, .Ltimeout
    str x5, [x4, #(30 * 8)]
    adr x5, timer_task_b
    mov x6, #0x345 // EL1h, D/A/F masked, IRQ unmasked.
    stp x5, x6, [x4, #248]
    adr x7, .Lvectors
    msr vbar_el1, x7
    adr x5, timer_task_a
    msr elr_el1, x5
    msr spsr_el1, x6
    mov sp, x19
    dsb sy
    msr cntp_tval_el0, x1
    mov x3, #1
    msr cntp_ctl_el0, x3
    mov x1, x2
    adr x30, .Ltimeout
    isb
    eret

.Ltimeout:
    // A missing IRQ still allows the worker to expire after one second.
    msr daifset, #2
    mov x0, #1
    b .Lfinish

.balign 2048
.Lvectors:
.rept 5
    b .Lunexpected
    .balign 128
.endr
    b .Lirq // Current EL, SPx, IRQ.
    .balign 128
.rept 10
    b .Lunexpected
    .balign 128
.endr

.Lirq:
    sub sp, sp, #FRAME
    stp x0, x1, [sp, #0]
    stp x2, x3, [sp, #16]
    stp x4, x5, [sp, #32]
    stp x6, x7, [sp, #48]
    stp x8, x9, [sp, #64]
    stp x10, x11, [sp, #80]
    stp x12, x13, [sp, #96]
    stp x14, x15, [sp, #112]
    stp x16, x17, [sp, #128]
    stp x18, x19, [sp, #144]
    stp x20, x21, [sp, #160]
    stp x22, x23, [sp, #176]
    stp x24, x25, [sp, #192]
    stp x26, x27, [sp, #208]
    stp x28, x29, [sp, #224]
    str x30, [sp, #240]
    mrs x0, elr_el1
    mrs x1, spsr_el1
    stp x0, x1, [sp, #248]
    mrs x19, tpidr_el1
    mov x0, #0x08010000
    ldr w1, [x0, #12] // GICC_IAR
    and w2, w1, #0x3ff
    cmp w2, #30
    b.ne .Lother_irq
    ldr x3, [x19, #PERIOD]
    msr cntp_tval_el0, x3
    isb
    dsb sy
    str w1, [x0, #16] // GICC_EOIR needs the full acknowledge token.
    ldr x0, [x19, #SAMPLE]
    ldr x1, [x19, #CURRENT]
    bl timer_next // Rust policy returns slot A, B or end-of-sample.
    cmp x0, #2
    b.eq .Ldone
    ldr x2, [x19, #CURRENT]
    add x3, x19, #SLOTS
    mov x4, sp
    str x4, [x3, x2, lsl #3]
    str x0, [x19, #CURRENT]
    ldr x4, [x3, x0, lsl #3]
    mov sp, x4
    ldp x0, x1, [sp, #248]
    msr elr_el1, x0
    msr spsr_el1, x1
    ldp x0, x1, [sp, #0]
    ldp x2, x3, [sp, #16]
    ldp x4, x5, [sp, #32]
    ldp x6, x7, [sp, #48]
    ldp x8, x9, [sp, #64]
    ldp x10, x11, [sp, #80]
    ldp x12, x13, [sp, #96]
    ldp x14, x15, [sp, #112]
    ldp x16, x17, [sp, #128]
    ldp x18, x19, [sp, #144]
    ldp x20, x21, [sp, #160]
    ldp x22, x23, [sp, #176]
    ldp x24, x25, [sp, #192]
    ldp x26, x27, [sp, #208]
    ldp x28, x29, [sp, #224]
    ldr x30, [sp, #240]
    add sp, sp, #FRAME
    eret

.Lother_irq:
    cmp w2, #1020
    b.hs .Lunexpected
    str w1, [x0, #16]
.Lunexpected:
    mov x0, #2
    b .Lfinish
.Ldone:
    mov x0, #0
.Lfinish:
    msr daifset, #0xf
    msr cntp_ctl_el0, xzr
    isb
    mrs x19, tpidr_el1
    ldr x3, [x19, #SAVED_TPIDR]
    msr tpidr_el1, x3
    ldp x1, x2, [x19, #SAVED_VBAR]
    ldr x3, [x19, #SAVED_SPSR]
    msr vbar_el1, x1
    msr elr_el1, x2
    msr spsr_el1, x3
    isb
    add sp, x19, #RECORD
    ldp x18, x19, [sp, #0]
    ldp x20, x21, [sp, #16]
    ldp x22, x23, [sp, #32]
    ldp x24, x25, [sp, #48]
    ldp x26, x27, [sp, #64]
    ldp x28, x29, [sp, #80]
    ldr x30, [sp, #96]
    add sp, sp, #112
    ret
.size timer_switch, .-timer_switch
