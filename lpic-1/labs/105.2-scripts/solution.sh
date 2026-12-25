sudo tee /usr/local/bin/countdown <<'END'
#!/bin/bash
if [ $# -ne 1 ] || ! [[ $1 =~ ^[0-9]+$ ]]; then
  echo "Usage: countdown N" >&2
  exit 2
fi
for i in $(seq "$1" -1 1); do
  echo "$i"
done
echo 'Go!'
END

sudo tee /usr/local/bin/savedir <<'END'
#!/bin/bash
# The quotes around every variable keep names with spaces in one piece.
dir=$1
archive=$2
if [ ! -d "$dir" ]; then
  echo "savedir: $dir is not a directory" | mail -s 'savedir failed' root
  exit 1
fi
tar -czf "$archive" -C "$(dirname "$dir")" "$(basename "$dir")"
END

sudo chmod 755 /usr/local/bin/countdown /usr/local/bin/savedir
countdown 3
