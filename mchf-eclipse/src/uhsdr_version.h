/*  -*-  mode: c; tab-width: 4; indent-tabs-mode: t; c-basic-offset: 4; coding: utf-8  -*-  */
/************************************************************************************
 **                                                                                 **
 **                                        UHSDR                                    **
 **               a powerful firmware for STM32 based SDR transceivers              **
 **                                                                                 **
 **---------------------------------------------------------------------------------**
 **                                                                                 **
 **  File name:                                                                     **
 **  Description:                                                                   **
 **  Last Modified:                                                                 **
 **  Licence:		GNU GPLv3                                                      **
 ************************************************************************************/

#define 	UHSDR_VER_MAJOR			"2"
#define 	UHSDR_VER_MINOR			"9"
#define 	UHSDR_VER_RELEASE		"48"

#define		UHSDR_BOOT_VERS			"5.0.4"   // N96K P2: bootloader upgraded to upstream 5.0.4 (UHSDR 2.12.2)


#ifdef SBLA									// Bootloader enables additional rf bands PCB
  #define	UHSDR_BOOT_VER			UHSDR_BOOT_VERS"a"
#elif SBLS									// Bootloader enables special debug capabilities
  #define	UHSDR_BOOT_VER			UHSDR_BOOT_VERS"s"
#else										// Standard Bootloader
  #define	UHSDR_BOOT_VER			UHSDR_BOOT_VERS
#endif

// UB3EAO RS918 N96K v1.0 - product identity. The numeric UHSDR_VER_* values above stay 2.9.48
// for EEPROM/config compatibility (mchf-eclipse/Makefile and ui_driver.c parse them); the visible
// product version is v1.0-ub3eao (author UB3EAO). Co-authors/attribution: docs/CREDITS.md.
// UHSDR_VERSION below stays derived from UHSDR_PRODUCT_VERSION, so the firmware is distinguishable
// from the official 2.9.48 base and from the Nizar 3V8MN fork.
#define     UHSDR_PRODUCT_NAME      "UB3EAO RS918 N96K"
#define     UHSDR_PRODUCT_VERSION   "v1.0-ub3eao"
#define     UHSDR_PRODUCT_AUTHOR    "UB3EAO"
#define     UHSDR_PRODUCT_REPO      "https://github.com/kramskois-boop/UB3EAO-RS918-N96K"

// trailing characters are needed for identifying version and building date+time in binary
#define	    UHSDR_VERSION           "fwv-"UHSDR_PRODUCT_VERSION
#define	    UHSDR_BUILD_DAT         "fwt-"__DATE__ " - " __TIME__
#define	    UHSDR_LICENCE           "GNU GPLv3"
#define     UHSDR_REPO              "github.com/df8oe/UHSDR"  // N96K P0-6: origin of this code base (upstream UHSDR, audit §6.3)
