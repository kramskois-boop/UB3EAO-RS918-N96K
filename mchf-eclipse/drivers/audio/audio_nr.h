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

#ifndef __AUDIO_NR_H
#define __AUDIO_NR_H

#include "uhsdr_board.h"

#ifdef USE_ALTERNATE_NR

// Audio sample buffers for exchanging data between the audio interrupt (which produces the
// noisy input samples and consumes the processed output samples) and the UI/PendSV context
// running the NR algorithm.  One buffer holds NR_BUFFER_SIZE complex samples: the first half
// is used for the input block, the second half for the output block (see audio_nr.c).
#define NR_BUFFER_NUM               4
#define NR_BUFFER_SIZE            256 // 4*256*8 -> 8192

typedef struct {
   COMP samples[NR_BUFFER_SIZE];
}  NR_Buffer;

// Pool of the NR exchange buffers.  The union/type names are historical: NR and a digital voice
// codec were mutually exclusive and shared this physical buffer area ("MultiModeBuffer").  Only
// the NR buffers are left now.
typedef union
{
    NR_Buffer nr_audio_buff[NR_BUFFER_NUM];
} MultiModeBuffer_t;

extern MultiModeBuffer_t mmb;

// we allow for one more pointer to a buffer as we have buffers
// why? because our implementation will only fill up the fifo only to N-1 elements
#define NR_BUFFER_FIFO_SIZE (NR_BUFFER_NUM+1)

#define NR_FFT_SIZE_128   128

// for the mcHF, we would uncomment all those four // !
//#if defined(STM32F7) || defined(STM32H7)
#define NR_FFT_L_2 (NR_FFT_SIZE_128 * 2) // for NR FFT size 256
//#else
//#define NR_FFT_L_2 (NR_FFT_SIZE_128) // for NR FFT size 128
//#endif

typedef struct NoiseReduction // declaration
{
	float32_t 					last_iFFT_result     [NR_FFT_L_2 / 2];
	float32_t 					last_sample_buffer_L [NR_FFT_L_2 / 2];
//	float32_t 					Hk                   [NR_FFT_L_2 / 2]; // gain factors
	float32_t 					FFT_buffer           [NR_FFT_L_2 * 2];
//	float32_t 					Nest                 [NR_FFT_L_2 / 2]; // noise estimates for the current and the last FFT frame
	float32_t 					vk; // saved 0.24kbytes
//	float32_t 					SNR_prio             [NR_FFT_L_2 / 2];
//	float32_t 					SNR_post             [NR_FFT_L_2 / 2];
	float32_t 					SNR_post_pos; // saved 0.24kbytes
//	float32_t 					Hk_old               [NR_FFT_L_2 / 2];
//	float32_t 					VAD;
//	float32_t					VAD_Esch; // holds the VAD sum for the Esh & Vary 2009 type of VAD
	int16_t						gain_display; // 0 = do not display gains, 1 = display bin gain in spectrum display, 2 = display long_tone_gain
	//											 3 = display bin gain multiplied with long_tone_gain
//	float32_t					notch1_f;
//	bool						notch1_enable;
//	float32_t					notch2_f;
//	bool						notch2_enable;
	//ulong						long_tone_counter;
} NoiseReduction;


// we need another struct, because of the need for strict allocation of memory for users of the
// mcHF hardware with small RAM (192 kb)
typedef struct NoiseReduction2 // declaration
{
  //float32_t 					X[NR_FFT_L_2 / 2][2]; // magnitudes of the current and the last FFT bins
	float32_t 					X[NR_FFT_L_2/2]; // magnitudes of the current and the last FFT bins
//	float32_t 					long_tone_gain[NR_FFT_L_2 / 2];
//	float32_t 					long_tone[NR_FFT_L_2 / 2][2];
//	int 						VAD_delay;
//	int 						VAD_duration; //takes the duration of the last vowel
//	uint32_t 					VAD_crash_detector; // this is counted upwards during speech detection, if noise is detected, it is reset to zero
	// if it exceeds a certain limit, noise estimate is done irrespective of the VAD value
	// this helps to get the noise estimate out of a very low position --> "VAD crash"
//	uint8_t						VAD_type; // 0 = Sohn et al. VAD, 1 = Esch & Vary 2009 VAD
//	bool 						notch_change; // indicates that notch filter has to be changed
//	uint32_t					long_tone_counter[NR_FFT_L_2 / 2]; // holds the notch index for every bin, the higher, the more notchworthy is a bin
	uint8_t						notch1_bin; // frequency bin where notch filter 1 has to work
//	uint8_t						max_bin; // holds the bin number of the strongest persistent tone during tone detection
//	float32_t					long_tone_max; // power value of the strongest persistent tone, used for max search
	bool						notch1_active; // is notch1 active?
//	bool						notch2_active; // is notch21 active?
//	bool						notch3_active; // is notch3 active?
//	bool						notch4_active; // is notch4 active?
	//float32_t					tax; // for NR devel2: noise output smoothing time constant = -tinc/ln(0.8)
	//int16_t						tax_int;
	//float32_t					tap; // for NR devel2: speech prob smoothing time constant = -tinc/ln(0.9) tinc = frame time (5.33ms)
	//int16_t						tap_int;
//	int16_t						asnr; // for NR devel2: active SNR in dB
//	float32_t					ax;  // NIZZ
//	float32_t					ap;  // NIZZ
//	float32_t					xih1;
//	float32_t					xih1r;
//	float32_t					pfac;
//	int16_t						snr_prio_min_int;
//	float32_t					snr_prio_min;   // NIZZ
//	int16_t						NN;// for musical noise reduction
//	int16_t						width;// for musical noise reduction
//	float32_t 					pre_power;// for musical noise reduction
//	float32_t					post_power;// for musical noise reduction
//	float32_t					power_ratio; // for musical noise reduction

 //	float32_t					power_threshold;
 //	int16_t						power_threshold_int;
} NoiseReduction2;

extern NoiseReduction  	NR; // declaration, definition is in audio_nr.c
extern NoiseReduction2  NR2; // declaration, definition is in audio_nr.c


// Restarts/clears the NR pipeline state and the shared mmb buffers (called when the pipeline
// has to start from silence, e.g. when leaving a digital mode or switching NR on).
void AudioNr_Prepare(void);

// N96K B3: coherent NR pipeline restart (audit R9/A4). AudioNr_Prepare() (UI context) only raises
// this request; the audio DMA ISR consumes it and drops its partially filled input block plus both
// FIFO directions in the context owning them (AudioNr_IsrRestart()).
extern __IO bool NR_restart_request;
void AudioNr_IsrRestart(void);

// N96K B3: restarts the NR pipeline on every NR off->on transition, whichever UI path did it.
void AudioNr_UpdateEnableState(bool nr_enabled);

void alternateNR_handle();

void do_alternate_NR();

// void  NR_RAZ_Buffers ();

// void alt_noise_blanking();
//void spectral_noise_reduction();
//void spectral_noise_reduction_2();
void spectral_noise_reduction_3();

void AudioNr_ActivateAutoNotch(uint8_t notch1_bin, bool notch1_active);



int NR_in_buffer_remove(NR_Buffer** c_ptr);
/* no room left in the buffer returns 0 */
int NR_in_buffer_add(NR_Buffer* c);
void NR_in_buffer_reset();
int8_t NR_in_has_data();



int NR_out_buffer_peek(NR_Buffer** c_ptr);
int NR_out_buffer_remove(NR_Buffer** c_ptr);
/* no room left in the buffer returns 0 */
int NR_out_buffer_add(NR_Buffer* c);
void NR_out_buffer_reset();
int8_t NR_out_has_data();
int32_t NR_out_has_room();
#endif

#endif
