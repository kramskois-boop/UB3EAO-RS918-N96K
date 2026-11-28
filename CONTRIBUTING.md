# Contribution Guide

This document describes some points about the contribution process for mcHF firmware and bootloader.

> **This repository** is **UB3EAO RS918 N96K v1.0** — a product fork of upstream UHSDR 2.9.48 +
> Nizar (3V8MN) 96k/12k integer DSP. Official repo:
> <https://github.com/kramskois-boop/UB3EAO-RS918-N96K>. **Author: UB3EAO**; co-authors —
> UHSDR project/team, Nizar 3V8MN and the project participants (full attribution in
> [docs/CREDITS.md](docs/CREDITS.md)). Product documentation is in `docs/` (mostly Russian: build,
> tests, safety, patch catalog). Project-specific rules:
>
> - **Toolchain: GCC 9.3.1 is mandatory** (xPack 9.3.1-1.3; `tools/build.py` looks for it). Firmware
>   built with GCC 15.2.1 links and passes tests but **hangs on the real RS-918** after the start-up
>   screen — such builds must not be published or flashed.
> - **Build:** `python tools/build.py all` (firmware + bootloader); optional `--opt-level O3`;
>   artifacts `.bin/.hex/.dfu` (DfuSe, Python3 hex2dfu) + `.elf/.map`. There are **no** `--freedv`/
>   `--full` options — the only product build is the default one. FreeDV was removed in B7 and must
>   not be re-introduced (see PLAN-DEV.md).
> - **Tests:** `python tests/run_all.py` — 1743 checks, 0 failed, 3 known; firmware warnings are
>   gated against `tests/warnings-baseline.txt` (50, firmware-only 46).
> - **Version:** product string `v1.0-ub3eao` (`fwv-v1.0-ub3eao` in the binary); the numeric UHSDR
>   version stays **2.9.48** for EEPROM/version logic — do not change it. Current release: v1.0,
>   package `release/v1.0`, annotated tag `v1.0`; the old GCC15 tags v1.0–v1.2 were removed.
> - **Branch policy:** development happens on `main`; no parallel feature branches are kept after
>   merge. See README.md, PLAN-DEV.md, docs/CHECKLIST.md and docs/CHANGELOG.md.

The upstream maintainer of UHSDR is DF8OE; this fork is maintained by the **UB3EAO RS918 N96K**
project (author — UB3EAO). The project is licensed under **GNU GPLv3** and is being developed
within an open community. Maintainer merges pull-requests, fixes critical bugs and manages
releases. Participation is appreciated; attribution rules — [docs/CREDITS.md](docs/CREDITS.md).

### Getting Started

Soon we'll point here to a document describing how to setup an environment to compile, upload and debug firmware. 

Meanwhile you may try the available .bin files and follow the instructions in the 
mchf-eclipse/bootloader/readme.txt how to upload these. 

### Pull-requests

If you fixed or added something useful to the project, you can send pull-request. It will be reviewed by coders and/or maintainer and accepted, or commented for rework, or declined.

We love pull requests. Here's a quick guide:

  * Make sure you have a [GitHub](https://www.github.com) account and read more about [pull requests](http://help.github.com/pull-requests/)
  * Fork the product repository in GitHub: <https://github.com/kramskois-boop/UB3EAO-RS918-N96K>
  * Clone your forked repository locally to your PC (`git clone ...`)
  * Add the product repository as "main"
    (`git remote add main https://github.com/kramskois-boop/UB3EAO-RS918-N96K.git`)
  * Upstream UHSDR (reference only) can be added as "upstream"
    (`git remote add upstream https://github.com/df8oe/UHSDR.git`)
  * Checkout the product branch `main` (`git checkout main`); this project works in `main` only
  * Create your feature branch (`git branch my-new-feature`)
  * Commit your changes and provide good explaination in the commit message (`git commit -m`)
  * If it took a while to complete the changes, consider rebasing (`git fetch main; git rebase main/main`) before pushing. This is generally strongly recommended to avoid nasty surprise during integration for the main repository maintainer.
  * Push the branch to your GitHub repository (`git push` / `git push -f` if you did an rebase)
  * It is strongly recommended that you do an operational test using a mcHF/RS-918 before you start a pull request. Firmware for hardware must be built with **GCC 9.3.1** only (GCC 15.2.1 builds hang after the splash screen).
  * Create new pull request at <https://github.com/kramskois-boop/UB3EAO-RS918-N96K/pulls> . Make sure to select branch `main` as target.
  
### Bugs
If you found an error, mistype or any other flawback in the project, please report about it using Issues. The more details you provide, the easier it can be reproduced and the faster it can be fixed.<br><br>

### Features
It you've got an idea about a new feature, it's most likely that you have do implement it on your own. If you cannot implement the feature, but it is very important, you can add a task in issues and tag it with "REQUEST:". Feature requests are discussed and may be realized shortly, later or never - there is no guarantee that requests will be accepted.<br><br>

### Coding Style Guide
The intention of these guidelines is to get easy to read, robust and maintainable code. In open source, other individuals should be able to read AND understand your code.
No one will be happy with all rules, but as long as the rules are usable, please consider following them. If you think the rules are not good, create a GitHub Issue and start the discussion.

  * __Code Formatting__: Leave aside all your personal preferences and follow the style used in most UHSDR files. 
    Some files come directly from external sources, we don't reformat these.
  *__Indention/Parentheses__: We use 4 spaces indent, no tabs. This allows all to see a proper indention no matter what tab size is configured in the editor. Parentheses are _always_ on a separate line, and are aligned with the statement above. If you are not following this strictly, at some point a automated code formatter will do it for you but this creates unnecessary "GitHub noise", so if possible stick to this rule. 

```C
 	bool foo(int in)
	{ 
		bool retval = 0;
		if (in = 0)
		{
			retval = 1;
		}
		return retval;
	}
```    
  * __No warnings__: Compiler should not issue any warning when it compiles UHSDR code.  	
  * __Single Return__: A function has only one *return* statement. Use a designated return value variable (retval) if necessary.
```C
	bool foo(int in)
	{ 
	
		if (in = 0)
		{
			return in;
		}
		else
		{
			return in*2;
		}
	}
```
 	We use
```C
 	bool foo(int in)
	{ 
		bool retval;
		if (in = 0)
		{
			retval = in;
		}
		else
		{
			retval = in*2;
		}
		return retval;
	}
```
 	
  * __Single Line Conditional statements__: please, always use parentheses. C is not Python and indention is easily broken, makes code very hard to debug. 
   
```C
	if 
		a = 3;
	else
		b = 2;
```
	
  We use
  
```C
	if 
	{
		a = 3;
	}
	else
	{
		b = 2;
	}
```
	
  * __Pointer Type Casting__: should be avoided or commented on: Do not remove type warnings just by using a cast operator! Identify the root cause. Most cases there will be a coding problem. If such a pointer cast is necessary, please provide a comment.  
```C
	void foo_with_float_pointer(float32_t* fp)
	{
		fp = sqrtf(*fp);
	}

    void bar_wrong(int32_t* value_p)
	{
	    // NOT WORKING CORRECTLY, BUT COMPILER WILL NOT COMPLAIN
	    foo_with_float_pointer((float32_t*)value_p);
	}
	
	void bar_correct(int32_t* value_p)
	{
	    // CORRECT
	    float32_t value_float = *value_p; 
	    foo_with_float_pointer(value_float);
	    *value_p = value_float; 
	}
```

#### File headers
All code files should bear the appropriate license in them. I.e. if using external files as a whole, leave the original license header in place. For our own files, license GPLv3 is to be used.
Please use the following header:

```
/*  -*-  mode: c; tab-width: 4; indent-tabs-mode: t; c-basic-offset: 4; coding: utf-8  -*-  */
/************************************************************************************
 **                                                                                **
 **                            UB3EAO RS918 N96K v1.0                            **
 **          (based on UHSDR, a firmware for STM32 based SDR transceivers)         **
 **                                                                                **
 **--------------------------------------------------------------------------------**
 **                                                                                **
 **  Description:   Please provide one                                             **
 **  Licence:		GNU GPLv3                                                      **
 ************************************************************************************/
```	
You may add Author / Maintainer fields, if this is appropriate.

### WIKI
To keep slowly changing documents up-2-date it will be great if you help to set up such documents in the WIKI area. They are quick-&-easy access to newcomers and will pleasure building and reduce questions which repeat frequently. The following documents can be accessed in the WIKI area:

  * Operating manual
  * Adjustment and configuration manual
  * Modification list
  * Guides for setup of firmware development software
  * Technical specifications
