ENTRY(_start)

MEMORY {
    /* QEMU virt -m 128M. The ELF is loaded 512 KiB above the start of RAM. */
    ram (rwx) : ORIGIN = 0x40080000, LENGTH = 0x07f80000
}

SECTIONS {
    .text : {
        KEEP(*(.text.boot))
        *(.text .text.*)
    } > ram
    .rodata : { *(.rodata .rodata.*) } > ram
    .data : { *(.data .data.*) } > ram
    .bss (NOLOAD) : {
        . = ALIGN(8);
        __bss_start = .;
        *(.bss .bss.* COMMON)
        . = ALIGN(8);
        __bss_end = .;
    } > ram
    .stack (NOLOAD) : {
        . = ALIGN(16);
        . += 0x4000;
        __stack_top = .;
    } > ram
    /DISCARD/ : { *(.eh_frame*) *(.comment) }
}
