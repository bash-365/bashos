ok 'missing_library is right' '[ "$(answer missing_library)" = libgreet.so.1 ]'
ok 'greet works for student' 'as_student "env -u LD_LIBRARY_PATH greet"'
ok 'greet works for every user' 'runuser -u nobody -- env -u LD_LIBRARY_PATH greet'
ok 'the library is still in /opt/greet/lib' '[ -f /opt/greet/lib/libgreet.so.1.0 ] && [ ! -L /opt/greet/lib/libgreet.so.1.0 ]'
ok 'the linker configuration names the directory' 'grep -hs "^[[:space:]]*/opt/greet/lib" /etc/ld.so.conf /etc/ld.so.conf.d/*.conf'
finish
