"""Original 24-second stereo pulse score with a rising four-note motif."""
import sys
import wave
import numpy as np

sr = 48000
track = np.zeros((sr*24,2))
rng = np.random.default_rng(29)


def hit(start, hz, amp, decay, pan=0, attack=.006, kind='bell'):
    start = int(start*sr)
    n = min(len(track)-start, round(6*decay*sr))
    t = np.arange(n)/sr
    phase = 2*np.pi*t*hz
    env = np.minimum(1,t/attack)*np.exp(-t/decay)
    if kind == 'drum':
        sound = np.sin(phase + 7*(1-np.exp(-t*32))) + .15*np.sin(2*phase)
    elif kind == 'air':
        noise = rng.normal(size=n)
        sound = noise - np.roll(noise,1)*.88
    else:
        sound = np.sin(phase)+.31*np.sin(2.002*phase)+.18*np.sin(3*phase)*np.exp(-t*4)
    track[start:start+n] += (amp*env*sound)[:,None] * np.sqrt([1-pan,1+pan])


for section, freq in enumerate([73.416,58.27,65.406,73.416,87.307,73.416]):
    at = 4*section
    hit(at, freq, .29, 2.4, attack=.11)
    for k in [1,1.5,2.25]:
        hit(at, freq*2*k, .054, 1.9, .36 if k==1 else -.36, attack=.52)
    for i in range(8):
        if i in [0,4] or (section in [2,4] and i in [3,6]):
            hit(at+i*.5, 49, .48 if i==0 else .28, .14, kind='drum')
        if section<5:
            hit(at+i*.5+.25,1,.033,.028,.32*(-1)**i,kind='air')
    for i, ratio in enumerate([2,3,4,4.5,3,4,6,4.5]):
        if section == 5 and i>4:
            break
        if section in (0,1,3) and i%2:
            continue
        hit(at+i*.5, freq*ratio,.12,.31,.4*(-1)**(i//2))
for at,hz in [(10.35,880),(10.47,1174.66),(13.55,587.33),(13.8,880),(14.05,1174.66)]:
    hit(at,hz,.115,.27)
for j in range(10):
    hit(16.15+j*.13,880 if j in (2,8) else 330,.09,.052)
for lag in (int(.25*sr),int(.375*sr)):
    track[lag:] += track[:-lag,::-1]*.13
track[-sr:] *= np.linspace(1,0,sr)[:,None]
audio = np.tanh(1.7*track)
with wave.open(sys.argv[1],'wb') as f:
    f.setparams((2,2,sr,0,'NONE','NONE'))
    f.writeframes((audio*28600/np.max(abs(audio))).astype('<i2').tobytes())
