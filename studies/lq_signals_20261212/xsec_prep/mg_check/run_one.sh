#!/bin/bash
# usage: run_one.sh <card_dir> <tag> <label1>:<width1> [<label2>:<width2> ...]
# width "card" = keep the card's width; anything else is put into "set param_card decay 9000007 <w>".
set -u
TOP=$HOME/Research/mg5_lqcheck
source $TOP/env.sh
CD=$1; TAG=$2; shift 2
W=$TOP/work/$TAG; mkdir -p $W/cards_used; cd $W
PROC=$(ls $CD/*_proc_card.dat); RUN=$(ls $CD/*_run_card.dat); PAR=$(ls $CD/*_param_card.dat); CUS=$(ls $CD/*_customizecards.dat)
cp $PROC $RUN $PAR $CUS $W/cards_used/
OUT=$(awk '/^output/{print $2}' $PROC)
[ -d $OUT ] || python $TOP/MG5_aMC_v2_6_5/bin/mg5_aMC $PROC > output.log 2>&1 || { echo OUTPUT FAILED; exit 1; }
# run card: identical except (1) nevents 5000 (only the cross section is needed), (2) the CMS template placeholder
# $DEFAULT_PDF_MEMBERS -> False and use_syst -> False (PDF/scale systematics weights only; no effect on sigma), (3) fixed seed.
seed=10
for spec in "$@"; do
  lab=${spec%%:*}; wid=${spec#*:}; seed=$((seed+1)); extra=""
  case "$wid" in *+bw*) extra="set run_card bwcutoff ${wid#*+bw}"; wid=${wid%%+bw*};; esac
  if [ "$wid" = 2body ] && [ -n "${W2:-}" ]; then wid=$W2
  elif [ "$wid" = 2body ]; then
    # width from MadGraph itself, 2-body decays only, on the param card exactly as customised in the first run
    cp $OUT/Cards/param_card.dat cards_used/param_card_customised.dat
    printf 'import model NLO_LQ_S3\ncompute_widths S3m43 --body_decay=2 --path=%s --output=%s\n' $W/cards_used/param_card_customised.dat $W/cards_used/param_card_widths2body.dat > cards_used/compute_widths.mg5
    python $TOP/MG5_aMC_v2_6_5/bin/mg5_aMC cards_used/compute_widths.mg5 > compute_widths.log 2>&1
    tot=$(awk '$1=="DECAY" && $2=="9000007"{print $3}' cards_used/param_card_widths2body.dat)
    # partial width to b mu- = total x BR(5 13)
    wid=$(awk '$1=="DECAY"{f=($2=="9000007")} f && $2==2 && (($3==5&&$4==13)||($3==13&&$4==5)){printf "%.6e", $1*T}' T=$tot cards_used/param_card_widths2body.dat)
    W2=$wid
    echo "== $TAG MadGraph 2-body TOTAL width of S3m43 (9000007): $tot GeV; partial width to b mu-: $wid GeV"
  fi
  sed -e 's/^ *50000 = nevents/  5000 = nevents/' -e 's/^ *0   = iseed/  '$seed'   = iseed/' \
      -e '/DEFAULT_PDF_MEMBERS/d' -e 's/^ *T  = use_syst/ F  = use_syst/' $RUN > $OUT/Cards/run_card.dat
  cp $PAR $OUT/Cards/param_card.dat
  diff $RUN $OUT/Cards/run_card.dat > cards_used/run_card_changes_$lab.diff
  { echo "launch $OUT -n run_$lab"; grep -v '^ *$' $CUS; [ "$wid" != card ] && echo "set param_card decay 9000007 $wid"; [ -n "$extra" ] && echo "$extra"; echo done; } > cards_used/launch_$lab.mg5
  python $TOP/MG5_aMC_v2_6_5/bin/mg5_aMC cards_used/launch_$lab.mg5 > launch_$lab.log 2>&1
  echo "== $TAG run_$lab (width $wid${extra:+, $extra}): $(grep -E 'Cross-section *:' launch_$lab.log | tail -1)"
done
