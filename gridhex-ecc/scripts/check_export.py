"""Measure a local film without modifying it. Requires ffmpeg and ffprobe on PATH."""
import argparse,subprocess,sys,json,math,os
from pathlib import Path
from fractions import Fraction
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('file',type=Path)
p.add_argument('--ratio',help='Intended canvas e.g. 9:16 or 16:9')
p.add_argument('--seconds',type=float)
p.add_argument('--tolerance',type=float,default=.15)
p.add_argument('--audio',action='store_true',help='Require audio')
p.add_argument('--full',action='store_true',help='Decode all video and audio streams and measure first audio track')
args=p.parse_args()
if not args.file.is_file():p.error('No input file')
if not math.isfinite(args.tolerance) or args.tolerance < 0:p.error('Expected a finite, nonnegative tolerance')
if args.seconds is not None and (not math.isfinite(args.seconds) or args.seconds <= 0):p.error('Expected a finite, positive duration')
path=str(args.file.resolve())
def run(a):
    r=subprocess.run(a,capture_output=True,text=True,encoding='utf8',errors='replace',stdin=subprocess.DEVNULL)
    if r.returncode:raise SystemExit(r.stderr[-900:] or 'Media command failed')
    return r
pr=json.loads(run(['ffprobe','-v','error','-show_format','-show_streams','-of','json',path]).stdout)
vs=[x for x in pr['streams'] if x['codec_type']=='video' and not x.get('disposition',{}).get('attached_pic')]
au=[x for x in pr['streams'] if x['codec_type']=='audio']
if not vs:p.error('No video stream')
v=vs[0];w,h=v['width'],v['height']
rot=next((int(x['rotation']) for x in v.get('side_data_list',[]) if 'rotation' in x),int(v.get('tags',{}).get('rotate',0)))
dar=v.get('display_aspect_ratio','')
def ratio(s):
    q=Fraction(s.replace(':','/'))
    if q<=0:raise ValueError('Positive aspect ratio required')
    return q
try:display=ratio(dar)
except (ZeroDivisionError,ValueError):display=Fraction(w,h)
if rot%180:display=1/display
def dur(x):
    try:return float(x.get('duration',''))
    except (TypeError,ValueError):return None
duration=dur(v) or dur(pr['format'])
report={'file':Path(path).name,'encoded_size':[w,h],'display_aspect':f'{display.numerator}:{display.denominator}','rotation':rot,'seconds':duration,'fps':v.get('avg_frame_rate'),'audio_streams':len(au),'decode':'not run'}
issues=[];notes=[]
if args.ratio is not None:
    try:
        expected=ratio(args.ratio)
    except (ValueError,ZeroDivisionError):
        p.error('Expected a positive display ratio such as 9:16')
    if abs(display/expected-1)>Fraction(3,1000):issues.append('Wrong display aspect ratio')
if args.seconds is not None and (duration is None or abs(duration-args.seconds)>args.tolerance):issues.append('Duration outside tolerance')
if args.audio and not au:issues.append('Missing audio')
if au and duration and dur(au[0]) is not None:
    report['audio_minus_video_s']=round(dur(au[0])-duration,3)
    if abs(report['audio_minus_video_s'])>.15:notes.append('Check tail and stream start offsets')
if args.full:
    run(['ffmpeg','-nostdin','-v','error','-xerror','-i',path,'-map','0:v','-map','0:a?','-f','null',os.devnull])
    report['decode']='passed'
    if au:
        t=run(['ffmpeg','-hide_banner','-nostats','-nostdin','-i',path,'-map','0:a:0','-af','loudnorm=print_format=json','-f','null',os.devnull]).stderr
        x=json.loads(t[t.rindex('{'):t.rindex('}')+1]);report['lufs_i']=x['input_i'];report['true_peak_dbtp']=x['input_tp']
        if not math.isfinite(float(x['input_i'])):
            notes.append('No measurable gated programme loudness. Check for silence.')
            if args.audio and x['input_tp']=='-inf':issues.append('Silent audio')
        if float(x['input_tp'])>=0:notes.append('True peak at or above 0 dBTP. Review the master for overs.')
report.update(failed_checks=issues,review=notes)
print(json.dumps(report,ensure_ascii=False,indent=2))
sys.exit(2 if issues else 0)
