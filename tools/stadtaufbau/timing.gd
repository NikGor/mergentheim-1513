extends RefCounted

## Снимок счётчиков за кадр. Расчёт разностей и запись в файл только после прохода.
var file: FileAccess
var schedule := FileAccess.open("/proc/thread-self/schedstat", FileAccess.READ)
var io := FileAccess.open("/proc/self/io", FileAccess.READ)
var stats := FileAccess.open("/proc/self/stat", FileAccess.READ)
var values := PackedFloat64Array()


func _init() -> void:
    var args := OS.get_cmdline_user_args()
    if args[0] == "--measure":
        file = FileAccess.open(args[1]+".timing",FileAccess.WRITE)
        file.store_line("us,unix_us,run_ns,wait_ns,read_bytes,major,compiles,objects")


func fields(handle: FileAccess) -> PackedStringArray:
    handle.seek(0)
    return handle.get_buffer(2048).get_string_from_ascii().replace("\n"," ").split(" ", false)


func sample(now: int) -> void:
    var sched := fields(schedule)
    var proc := fields(stats)
    var input := fields(io)
    var compiled := 0
    for key in [RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_CANVAS,
            RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_MESH,
            RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_SURFACE,
            RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_DRAW,
            RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_SPECIALIZATION]:
        compiled += RenderingServer.get_rendering_info(key)
    values.append_array(PackedFloat64Array([now, roundi(Time.get_unix_time_from_system()*1000000),
        int(sched[0]), int(sched[1]), int(input[input.find("read_bytes:")+1]), int(proc[11]),
        compiled, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME)]))


func flush() -> void:
    for i in range(0,values.size(),8):
        file.store_line("%d,%d,%d,%d,%d,%d,%d,%d" % Array(values.slice(i,i+8)))
    file.flush()
    values.clear()
