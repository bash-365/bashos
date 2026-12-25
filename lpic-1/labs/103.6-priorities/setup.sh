pkill -KILL -x 'crunch|important|indexer' || true
for name in crunch important indexer; do
  printf '#!/bin/bash\nwhile :; do sleep 1; done\n' >"/usr/local/bin/$name"
  chmod 755 "/usr/local/bin/$name"
done
systemd-run -q --collect --uid=student /usr/local/bin/crunch
systemd-run -q --collect --uid=student /usr/local/bin/important
sleep 0.5
blank_answers default_nice
