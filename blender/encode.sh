#!/bin/bash
# encode.sh <shot> : PNG sequence out/<shot>/<shot>_####.png (first = 0994 = local -6) -> out/<shot>.mov
# ProRes 422 HQ, 30 fps, 10-bit 4:2:2, bt709 matrix / primaries / transfer tags, video range
set -e
cd "$(dirname "$0")"
S=$1
VF="scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv422p10le,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
ffmpeg -hide_banner -loglevel error -y -framerate 30 -start_number 994 -i "out/$S/${S}_%04d.png" -vf "$VF" -c:v prores_ks -profile:v 3 -vendor apl0 -bits_per_mb 8000 -pix_fmt yuv422p10le -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -movflags +write_colr -bsf:v prores_metadata=color_primaries=bt709:color_trc=bt709:colorspace=bt709 -r 30 -an "out/$S.mov"
ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=codec_name,profile,codec_tag_string,width,height,pix_fmt,r_frame_rate,nb_read_frames,color_range,color_space,color_transfer,color_primaries:format=duration -of default=nw=1 "out/$S.mov"
