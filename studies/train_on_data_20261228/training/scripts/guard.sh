# Sourced at the start of every job:  source guard.sh <largest file count at which this job may start>
# Stops if there are too many files, or if BumpNet's code or the data histograms are not the ones of stage 1.
GD=/storage/agrp/berkom/atlas-utilization/work/tails_rebuild_20261212/data_build/fullrun_bumpnet_cropped.root
nf() { lfs quota -u berkom /storage | tail -1 | awk '{print $6}'; }
n=$(nf); echo "files in /storage/agrp/berkom: $n (this job may start up to $1)"
if [ -z "$n" ] || [ "$n" -gt "$1" ]; then echo "STOP: file count too high or unknown"; exit 3; fi
c=$(cd /storage/agrp/berkom/bumpnet/BumpNet-main && find . -name '*.py' -type f | LC_ALL=C sort | xargs md5sum | md5sum | cut -c1-32)
[ "$c" = d9ba0ed5afa7129e1eba201c57cfcf07 ] || { echo "STOP: BumpNet's code changed ($c)"; exit 6; }
echo "372f325b6400eb8c3f4a1a7e8e8ccd7177b996296f80c39ce05da74f8ed2ec3a  $GD" | sha256sum -c - || { echo "STOP: data file changed"; exit 7; }
(cd /storage/agrp/berkom/bumpnet/work/data_training_20261229/ours && sha256sum --quiet -c SHA256SUMS.txt) || { echo "STOP: our scripts are not the committed ones"; exit 8; }
echo "BumpNet code, data file and our scripts: as expected"
