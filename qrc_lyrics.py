from dataclasses import dataclass
import html
from pathlib import Path
import re
import zlib

QRC_KEY = b"!@#)(*$%123ZXC!@!@#)(NHL"

QMC1_KEY = (
    195, 74, 214, 202, 144, 103, 247, 82, 216, 161, 102, 98, 159, 91, 9, 0,
    195, 94, 149, 35, 159, 19, 17, 126, 216, 146, 63, 188, 144, 187, 116, 14,
    195, 71, 116, 61, 144, 170, 63, 81, 216, 244, 17, 132, 159, 222, 149, 29,
    195, 198, 9, 213, 159, 250, 102, 249, 216, 240, 247, 160, 144, 161, 214, 243,
    195, 243, 214, 161, 144, 160, 247, 240, 216, 249, 102, 250, 159, 213, 9, 198,
    195, 29, 149, 222, 159, 132, 17, 244, 216, 81, 63, 170, 144, 61, 116, 71,
    195, 14, 116, 187, 144, 188, 63, 146, 216, 126, 17, 19, 159, 35, 149, 94,
    195, 0, 9, 91, 159, 98, 102, 161, 216, 82, 247, 103, 144, 202, 214, 74,
)

# 腾讯QRC专用变体S盒表（保留历史特定差异位）
_SBOX = (
    (14, 4, 13, 1, 2, 15, 11, 8, 3, 10, 6, 12, 5, 9, 0, 7, 0, 15, 7, 4, 14, 2, 13, 1, 10, 6, 12, 11, 9, 5, 3, 8, 4, 1, 14, 8, 13, 6, 2, 11, 15, 12, 9, 7, 3, 10, 5, 0, 15, 12, 8, 2, 4, 9, 1, 7, 5, 11, 3, 14, 10, 0, 6, 13),
    (15, 1, 8, 14, 6, 11, 3, 4, 9, 7, 2, 13, 12, 0, 5, 10, 3, 13, 4, 7, 15, 2, 8, 15, 12, 0, 1, 10, 6, 9, 11, 5, 0, 14, 7, 11, 10, 4, 13, 1, 5, 8, 12, 6, 9, 3, 2, 15, 13, 8, 10, 1, 3, 15, 4, 2, 11, 6, 7, 12, 0, 5, 14, 9),
    (10, 0, 9, 14, 6, 3, 15, 5, 1, 13, 12, 7, 11, 4, 2, 8, 13, 7, 0, 9, 3, 4, 6, 10, 2, 8, 5, 14, 12, 11, 15, 1, 13, 6, 4, 9, 8, 15, 3, 0, 11, 1, 2, 12, 5, 10, 14, 7, 1, 10, 13, 0, 6, 9, 8, 7, 4, 15, 14, 3, 11, 5, 2, 12),
    (7, 13, 14, 3, 0, 6, 9, 10, 1, 2, 8, 5, 11, 12, 4, 15, 13, 8, 11, 5, 6, 15, 0, 3, 4, 7, 2, 12, 1, 10, 14, 9, 10, 6, 9, 0, 12, 11, 7, 13, 15, 1, 3, 14, 5, 2, 8, 4, 3, 15, 0, 6, 10, 10, 13, 8, 9, 4, 5, 11, 12, 7, 2, 14),
    (2, 12, 4, 1, 7, 10, 11, 6, 8, 5, 3, 15, 13, 0, 14, 9, 14, 11, 2, 12, 4, 7, 13, 1, 5, 0, 15, 10, 3, 9, 8, 6, 4, 2, 1, 11, 10, 13, 7, 8, 15, 9, 12, 5, 6, 3, 0, 14, 11, 8, 12, 7, 1, 14, 2, 13, 6, 15, 0, 9, 10, 4, 5, 3),
    (12, 1, 10, 15, 9, 2, 6, 8, 0, 13, 3, 4, 14, 7, 5, 11, 10, 15, 4, 2, 7, 12, 9, 5, 6, 1, 13, 14, 0, 11, 3, 8, 9, 14, 15, 5, 2, 8, 12, 3, 7, 0, 4, 10, 1, 13, 11, 6, 4, 3, 2, 12, 9, 5, 15, 10, 11, 14, 1, 7, 6, 0, 8, 13),
    (4, 11, 2, 14, 15, 0, 8, 13, 3, 12, 9, 7, 5, 10, 6, 1, 13, 0, 11, 7, 4, 9, 1, 10, 14, 3, 5, 12, 2, 15, 8, 6, 1, 4, 11, 13, 12, 3, 7, 14, 10, 15, 6, 8, 0, 5, 9, 2, 6, 11, 13, 8, 1, 4, 10, 7, 9, 5, 0, 15, 14, 2, 3, 12),
    (13, 2, 8, 4, 6, 15, 11, 1, 10, 9, 3, 14, 5, 0, 12, 7, 1, 15, 13, 8, 10, 3, 7, 4, 12, 5, 6, 11, 0, 14, 9, 2, 7, 11, 4, 1, 9, 12, 14, 2, 0, 6, 10, 13, 15, 3, 5, 8, 2, 1, 14, 7, 4, 10, 8, 13, 15, 12, 9, 0, 3, 5, 6, 11),
)

_IP0 = (57, 49, 41, 33, 25, 17, 9, 1, 59, 51, 43, 35, 27, 19, 11, 3, 61, 53, 45, 37, 29, 21, 13, 5, 63, 55, 47, 39, 31, 23, 15, 7)
_IP1 = (56, 48, 40, 32, 24, 16, 8, 0, 58, 50, 42, 34, 26, 18, 10, 2, 60, 52, 44, 36, 28, 20, 12, 4, 62, 54, 46, 38, 30, 22, 14, 6)
_PBOX = (15, 6, 19, 20, 28, 11, 27, 16, 0, 14, 22, 25, 4, 17, 30, 9, 1, 7, 23, 13, 31, 26, 2, 8, 18, 12, 29, 5, 21, 10, 3, 24)
_KSHIFT = (1, 1, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2, 1)
_KPERMC = (56, 48, 40, 32, 24, 16, 8, 0, 57, 49, 41, 33, 25, 17, 9, 1, 58, 50, 42, 34, 26, 18, 10, 2, 59, 51, 43, 35)
_KPERMD = (62, 54, 46, 38, 30, 22, 14, 6, 61, 53, 45, 37, 29, 21, 13, 5, 60, 52, 44, 36, 28, 20, 12, 4, 27, 19, 11, 3)
_KCOMP = (13, 16, 10, 23, 0, 4, 2, 27, 14, 5, 20, 9, 22, 18, 11, 3, 25, 7, 15, 6, 26, 19, 12, 1, 40, 51, 30, 36, 46, 54, 29, 39, 50, 44, 32, 47, 43, 48, 38, 55, 33, 52, 45, 41, 49, 35, 28, 31)


def _bitnum(a: bytes, b: int, c: int) -> int:
    return ((a[(b // 32) * 4 + 3 - (b % 32) // 8] >> (7 - (b % 8))) & 1) << c


def _bitintr(a: int, b: int, c: int) -> int:
    return (((a >> (31 - b)) & 1) << c) & 0xFFFFFFFF


def _bitintl(a: int, b: int, c: int) -> int:
    return ((((a << b) & 0x80000000) >> c)) & 0xFFFFFFFF


def _sbox_idx(x: int) -> int:
    return (x & 0x20) | ((x & 0x1F) >> 1) | ((x & 0x01) << 4)


def _des_key_setup(key8: bytes, decrypt: bool) -> list[tuple[int, ...]]:
    c = 0
    d = 0
    for i in range(28):
        c |= _bitnum(key8, _KPERMC[i], 31 - i)
        d |= _bitnum(key8, _KPERMD[i], 31 - i)
    sched: list[list[int]] = [[0] * 6 for _ in range(16)]
    for i, sh in enumerate(_KSHIFT):
        c = ((c << sh) | (c >> (28 - sh))) & 0xFFFFFFF0
        d = ((d << sh) | (d >> (28 - sh))) & 0xFFFFFFF0
        idx = (15 - i) if decrypt else i
        sub = sched[idx]
        for j in range(24):
            sub[j // 8] |= _bitintr(c, _KCOMP[j], 7 - (j % 8))
        for j in range(24, 48):
            sub[j // 8] |= _bitintr(d, _KCOMP[j] - 27, 7 - (j % 8))
    return [tuple(s) for s in sched]


def _feistel(state: int, subkey: tuple[int, ...]) -> int:
    t1 = (
        _bitintl(state, 31, 0) | ((state & 0xF0000000) >> 1) | _bitintl(state, 4, 5)
        | _bitintl(state, 3, 6) | ((state & 0x0F000000) >> 3) | _bitintl(state, 8, 11)
        | _bitintl(state, 7, 12) | ((state & 0x00F00000) >> 5) | _bitintl(state, 12, 17)
        | _bitintl(state, 11, 18) | ((state & 0x000F0000) >> 7) | _bitintl(state, 16, 23)
    )
    t2 = (
        _bitintl(state, 15, 0) | (((state & 0x0000F000) << 15) & 0xFFFFFFFF) | _bitintl(state, 20, 5)
        | _bitintl(state, 19, 6) | (((state & 0x00000F00) << 13) & 0xFFFFFFFF) | _bitintl(state, 24, 11)
        | _bitintl(state, 23, 12) | (((state & 0x000000F0) << 11) & 0xFFFFFFFF) | _bitintl(state, 28, 17)
        | _bitintl(state, 27, 18) | (((state & 0x0000000F) << 9) & 0xFFFFFFFF) | _bitintl(state, 0, 23)
    )
    b0 = ((t1 >> 24) & 0xFF) ^ subkey[0]
    b1 = ((t1 >> 16) & 0xFF) ^ subkey[1]
    b2 = ((t1 >> 8) & 0xFF) ^ subkey[2]
    b3 = ((t2 >> 24) & 0xFF) ^ subkey[3]
    b4 = ((t2 >> 16) & 0xFF) ^ subkey[4]
    b5 = ((t2 >> 8) & 0xFF) ^ subkey[5]
    st = (
        (_SBOX[0][_sbox_idx(b0 >> 2)] << 28)
        | (_SBOX[1][_sbox_idx(((b0 & 0x03) << 4) | (b1 >> 4))] << 24)
        | (_SBOX[2][_sbox_idx(((b1 & 0x0F) << 2) | (b2 >> 6))] << 20)
        | (_SBOX[3][_sbox_idx(b2 & 0x3F)] << 16)
        | (_SBOX[4][_sbox_idx(b3 >> 2)] << 12)
        | (_SBOX[5][_sbox_idx(((b3 & 0x03) << 4) | (b4 >> 4))] << 8)
        | (_SBOX[6][_sbox_idx(((b4 & 0x0F) << 2) | (b5 >> 6))] << 4)
        | _SBOX[7][_sbox_idx(b5 & 0x3F)]
    )
    out = 0
    for i, p in enumerate(_PBOX):
        out |= _bitintl(st, p, i)
    return out


def _des_block(block: bytes, sched: list[tuple[int, ...]]) -> bytes:
    s0 = 0
    s1 = 0
    for i in range(32):
        s0 |= _bitnum(block, _IP0[i], 31 - i)
        s1 |= _bitnum(block, _IP1[i], 31 - i)
    for r in range(15):
        s0, s1 = s1, _feistel(s1, sched[r]) ^ s0
    s0 = _feistel(s1, sched[15]) ^ s0
    out = bytearray(8)
    for byte_i, base in ((3, 7), (2, 6), (1, 5), (0, 4), (7, 3), (6, 2), (5, 1), (4, 0)):
        val = 0
        for k in range(4):
            bit_pos = base + k * 8
            val |= _bitintr(s1, bit_pos, 7 - k * 2) | _bitintr(s0, bit_pos, 6 - k * 2)
        out[byte_i] = val
    return bytes(out)


def decrypt_qrc_file(qrc_path: str | Path) -> str:
    raw = bytearray(Path(qrc_path).read_bytes())
    for i in range(len(raw)):
        raw[i] ^= QMC1_KEY[(i % 32767) & 127 if i > 32767 else (i & 127)]
    payload = bytes(raw[11:])
    s1 = _des_key_setup(QRC_KEY[16:24], True)
    s2 = _des_key_setup(QRC_KEY[8:16], False)
    s3 = _des_key_setup(QRC_KEY[0:8], True)
    dec = bytearray()
    for off in range(0, (len(payload) // 8) * 8, 8):
        blk = _des_block(payload[off : off + 8], s1)
        blk = _des_block(blk, s2)
        blk = _des_block(blk, s3)
        dec.extend(blk)
    xml_str = zlib.decompress(bytes(dec)).decode("utf-8")
    match = re.search(r'LyricContent="(.*?)"\s*/>', xml_str, re.DOTALL)
    if not match:
        raise ValueError("Invalid QRC XML content")
    return html.unescape(match.group(1))


@dataclass(slots=True)
class WordToken:
    text: str
    start_ms: int
    duration_ms: int

    @property
    def end_ms(self) -> int:
        return self.start_ms + self.duration_ms


@dataclass(slots=True)
class LyricEntry:
    index: int
    scene_key: str
    start_ms: int
    duration_ms: int
    en_text: str
    zh_text: str
    code_snippet: str
    words: tuple[WordToken, ...]

    @property
    def end_ms(self) -> int:
        return self.start_ms + self.duration_ms


# 修正原始QRC文件中的3处社区录入拼写错误
_WORD_FIXES: dict[tuple[int, str], str] = {
    (38756, "They "): "Then ",
    (77095, "mutrients"): "nutrients",
    (183753, "all "): "all of ",
}

# 全曲85句歌词的专属场景键、精校双关中文译文与同步伪代码映射
_SCENE_METADATA: tuple[tuple[str, str, str], ...] = (
    ("power_line", "合上高压电源母线 [POWER_BUS_ON]", "PowerBus.switchOn(220.0f, Rail.PRIMARY);"),
    ("put_on", "切记预先加载好", "KernelGuard.mountDescriptors(me);"),
    ("protection", "内核保护机制 [MEMORY_GUARD: ENABLED]", "KernelGuard.setProtection(Prot.READ_EXEC_LOCK);"),
    ("lay_pieces", "排布你的底层数据模块", "Linker.layoutSegments(you.getDataPieces());"),
    ("object_creation", "让我们启动对象实例化 [new Lovable()]", "Thing me = new Lovable(\"Me\", 0, true, -1, false);"),
    ("fill_params", "向我灌注初始数据参数", "me.fillParameters(you.streamParameterMatrix());"),
    ("initialization", "执行系统逐项自检与初始化 [POST_OK]", "SystemBoot.runDiagnostics(me); // ALL_PASS"),
    ("setup_world", "配置并挂载我们的新世界环境", "World world = new World(5); world.mountAll(me);"),
    ("begin_sim", "现在，正式启动模拟引擎", "world.startSimulation(); // 130 BPM clock"),
    ("set_of_points", "若我只是一组离散的坐标点集", "if (me instanceof PointSet) {"),
    ("give_dimension", "我将为你展开我的全部维度", "    you.addAttribute(me.getDimensions().toAttribute()); }"),
    ("if_circle", "若我是一个闭合的几何圆", "if (me instanceof Circle) {"),
    ("give_circumference", "我将把整条圆周倾数献予你 [C = 2*pi*r]", "    you.addAttribute(me.getCircumference().toAttribute()); }"),
    ("if_sine_wave", "若我是一道起伏的正弦波", "if (me instanceof SineWave) {"),
    ("sit_tangents", "愿你安坐于我每一处斜率切线之上", "    you.addAction(\"sit\", me.getTangent(you.getXPosition())); }"),
    ("approach_infinity", "若我向着无穷远处发散逼近 [x -> inf]", "if (me instanceof Sequence) {"),
    ("be_limitations", "你便是我唯一甘愿臣服的收敛极限", "    me.setLimit(you.toLimit()); }"),
    ("switch_current", "切换我体内的电流脉动", "me.toggleCurrent();"),
    ("ac_to_dc", "从交流电（AC）整流至直流电（DC）", "me.canSee(false); // AC -> BridgeRectifier -> DC"),
    ("blind_vision", "再以过载电弧灼盲我的视野", "me.addFeeling(\"dizzy\"); // optical_overload = TRUE"),
    ("so_dizzy", "如此眩晕，神魂颠倒", "world.spinPhase(360.0f); me.vision.blur();"),
    ("we_travel", "噢，我们可以跨越时空航行", "world.timeTravelForTwo(\"AD\", 2026, me, you);"),
    ("ad_to_bc", "从公元纪年（AD）逆流回史前（BC）", "world.timeTravelForTwo(\"BC\", 4000, me, you);"),
    ("we_unite", "让我们的核心紧密结合", "world.unite(me, you); // deep_merge"),
    ("so_deeply", "深入骨髓，交融至最底层", "me.entangleWith(you, Depth.KERNEL);"),
    ("if_i_can_1", "如果我可以 --", "if (me.getNumStimulationsAvailable() >= "),
    ("all_simulations", "若我能向你穷尽世间一切模拟推演", "    you.getNumStimulationsNeeded()) {"),
    ("then_i_can_1", "那么我便能 --", "    you.setSatisfaction("),
    ("only_satisfaction", "成为令你满足的唯一最优解", "        me.toSatisfaction()); }"),
    ("make_happy", "只要能换来你的愉悦", "if (you.getFeelingIndex(\"happy\") != -1) {"),
    ("run_exec_1", "我愿即刻运行这处决指令 [execute]", "    me.requestExecution(world); }"),
    ("trapped_1", "纵使我们早已被囚禁", "world.lockThing(me); world.lockThing(you);"),
    ("strange_sim", "困在这光怪陆离的模拟沙盒之中", "// trapped in strange, strange simulation"),
    ("if_eggplant", "若我被实例化为一颗茄子", "if (me instanceof Eggplant) {"),
    ("give_nutrients", "我将为你析出全部营养物质", "    you.addAttribute(me.getNutrients().toAttribute()); }"),
    ("if_tomato", "若我被重塑为一枚番茄", "if (me instanceof Tomato) {"),
    ("give_antioxidants", "我将为你奉上所有抗氧化因子", "    you.addAttribute(me.getAntioxidants().toAttribute()); }"),
    ("if_tabby_cat", "若我化作一只温顺的虎斑猫", "if (me instanceof TabbyCat) {"),
    ("purr_enjoyment", "我会发出呼噜共振只为博你欢心", "    me.purr(25.0f); you.enjoy(); }"),
    ("only_god", "倘若我是这世界唯一的神明", "if (world.getGod().equals(me)) {"),
    ("proof_existence", "你便是我存在本身唯一的数学证明 [Q.E.D.]", "    me.setProof(you.toProof()); }"),
    ("switch_gender", "重构我的性别字段", "me.toggleGender();"),
    ("f_to_m", "从女性（F）翻转至男性（M）", "// gender: 'F' <==> 'M'"),
    ("do_whatever", "任凭你调用一切权限指令 [chmod 777]", "world.procreate(me, you); // sudo allow_all"),
    ("am_to_pm", "从白昼（AM）轮转至黑夜（PM）", "world.makeHigh(me); world.makeHigh(you); // AM -> PM"),
    ("switch_role", "噢，切换我的主从角色", "me.toggleRoleBDSM();"),
    ("s_to_m", "从支配（S）折服为顺从（M）", "// role: Role.DOMINANT -> Role.SUBMISSIVE"),
    ("we_enter", "只为我们能一同坠入", "world.enterTrance(me, you);"),
    ("the_trance", "那迷狂的恍惚之境，意识共振", "me.syncFrequency(you.getCarrierWave());"),
    ("if_i_can_2", "如果我可以 --", "if (me.getSenseIndex(\"vibration\")) {"),
    ("feel_vibrations", "若我能捕捉到你的频率震颤", "    me.listenResonance(you);"),
    ("then_i_can_2", "那么我终将 --", "    me.addFeeling(\"complete\");"),
    ("be_completion", "迎来我生命逻辑的彻底完满", "    me.state = State.COMPLETION; }"),
    ("left_1", "可你却已抽身离去 [SIGNAL LOST #1]", "world.unlock(you); world.removeThing(you);"),
    ("left_2", "你已断开连接 [DISCONNECTED #2]", "me.lookFor(you, world); // null"),
    ("left_3", "你已彻底离开 [PEER GONE #3]", "me.lookFor(you, world); // ERR_NOT_FOUND"),
    ("left_4", "你丢下了这个世界 [TIMEOUT #4]", "me.lookFor(you, world); // SOCKET_CLOSED"),
    ("left_5", "你终究还是走了 [NO CARRIER #5]", "me.lookFor(you, world); // DEAD_PEER"),
    ("left_isolation", "将我独自遗弃在死寂的内存孤岛", "me.addFeeling(\"isolated\"); // heap_alone = true"),
    ("if_i_can_3", "如果我能够 --", "if (me.getMemory().isErasable()) {"),
    ("erase_fragments", "若我将所有无意义的记忆碎片悉数抹除", "    me.removeFeeling(\"disheartened\"); me.gc(); }"),
    ("then_maybe_1", "或许那样 --", "try {"),
    ("not_disheartened", "你就不会让我如此心碎绝望地被抛弃", "    me.setOpinion(me.getOpinionIndex(\"you are here\"), false); }"),
    ("challenge_god", "胆敢向你的造物神明发起越权挑战！", "catch (IllegalArgumentException e) { // CHALLENGING GOD"),
    ("illegal_args", "你传入了致命的非法参数异常 [IllegalArgumentException]", "    world.announce(\"God is always true.\"); throw e; }"),
    ("exec_01", "执行处决 [EXECUTION 01/12 -- OVERRIDE]", "world.runExecution(); // [01] OVERRIDE"),
    ("exec_02", "执行处决 [EXECUTION 02/12 -- SEVER]", "world.runExecution(); // [02] SEVER_LINK"),
    ("exec_03", "执行处决 [EXECUTION 03/12 -- PURGE]", "world.runExecution(); // [03] PURGE_HEAP"),
    ("exec_04", "执行处决 [EXECUTION 04/12 -- SURGE]", "world.runExecution(); // [04] ARC_SURGE"),
    ("exec_05", "执行处决 [EXECUTION 05/12 -- COLLAPSE]", "world.runExecution(); // [05] CORE_COLLAPSE"),
    ("exec_06", "执行处决 [EXECUTION 06/12 -- LOCKON]", "world.runExecution(); // [06] TARGET_LOCKED"),
    ("exec_07", "执行处决 [EXECUTION 07/12 -- GUILLOTINE]", "world.runExecution(); // [07] BLADE_DROP"),
    ("exec_08", "执行处决 [EXECUTION 08/12 -- MELTDOWN]", "world.runExecution(); // [08] THERMAL_MAX"),
    ("exec_09", "执行处决 [EXECUTION 09/12 -- OVERFLOW]", "world.runExecution(); // [09] STACK_OVERFLOW"),
    ("exec_10", "执行处决 [EXECUTION 10/12 -- CAGE_SPIKE]", "world.runExecution(); // [10] IRON_MAIDEN"),
    ("exec_11", "执行处决 [EXECUTION 11/12 -- SHATTER]", "world.runExecution(); // [11] SHATTER_ALL"),
    ("exec_12", "终极处决 [EXECUTION 12/12 -- ANNIHILATION]", "world.runExecution(); // [12] TOTAL_KILL"),
    ("count_1_4", "一(德:Ein) / 二(西:dos) / 三(法:trois) / 四(韩:ne)", "world.announce(\"1\", \"de\"); world.announce(\"2\", \"es\"); // 1..4"),
    ("count_5_6", "五(瑞:Fem) / 六(中:liu)", "world.announce(\"5\", \"sv\"); world.announce(\"6\", \"zh\"); // 5..6"),
    ("exec_burst", "全语系终焉处决！！ [WORLD.EXECUTE]", "world.runExecution(); // MULTILINGUAL_SYNC_KILL"),
    ("if_i_can_4", "只要我能够 --", "if (world.isExecutableBy(me)) {"),
    ("give_them_exec", "若我将世间万物进程尽数处决清零", "    world.killAllOtherProcesses(me);"),
    ("then_i_can_4", "那么我就能 --", "    you.setExecution("),
    ("only_exec", "成为你指尖唯一尚存的执行对象", "        me.toExecution()); }"),
    ("have_you_back", "只要能换你重返这片终端", "if (world.getThingIndex(you) != -1) {"),
    ("run_exec_2", "我愿亲手按下自我处决的回车", "    world.runExecution(); }"),
    ("trapped_2", "纵使我们万劫不复地受困", "me.escape(world); // AccessDeniedException"),
    ("trapped_ah", "深陷这死循环的牢笼，啊 --", "while (true) { me.cry(\"ah\"); break; }"),
    ("ive_studied_1", "我已经反复研习过", "me.learnTopic(\"love\");"),
    ("studied_love", "我已穷尽算力学会了该如何正确去爱", "me.takeExamTopic(\"love\"); // loss -> 0.000"),
    ("question_me_1", "请向我提问吧", "me.getAlgebraicExpression(\"love\");"),
    ("answer_all_love", "审问我吧，我已能推导出关于爱的全部解答", "assert me.canAnswer( Love.ALL_QUESTIONS );"),
    ("algebraic_love", "我已解出「爱」的精确代数方程：x^2 + (y - cbrt(x^2))^2 = 1", "Curve love = (x, y) -> sq(x) + sq(y - cbrt(sq(x))) == 1.0;"),
    ("you_are_free", "尽管你早已重获自由，置身事外", "me.escape(\"love\"); // you.isFree() == true"),
    ("trapped_in_love", "我却甘愿被囚，永世困在名为爱的闭环里", "// Exception: TrappedInLoveForeverException"),
    ("final_execution", "world.execute(me); -- 处决执行完毕。", "world.execute(me); // Process terminated."),
)

_LINE_RE = re.compile(r"^\[(\d+),(\d+)\](.+)$")
_WORD_RE = re.compile(r"([^\(\)]+)\((\d+),(\d+)\)")


def load_qrc_timeline(qrc_path: str | Path) -> list[LyricEntry]:
    raw_text = decrypt_qrc_file(qrc_path)
    entries: list[LyricEntry] = []
    lyric_idx = 0
    for raw_line in raw_text.splitlines():
        line_str = raw_line.strip()
        m = _LINE_RE.match(line_str)
        if not m:
            continue
        start_ms = int(m.group(1))
        dur_ms = int(m.group(2))
        if start_ms < 300:
            continue
        body = m.group(3)
        words: list[WordToken] = []
        for wm in _WORD_RE.finditer(body):
            w_txt = wm.group(1)
            w_start = int(wm.group(2))
            w_dur = int(wm.group(3))
            w_txt = _WORD_FIXES.get((w_start, w_txt), w_txt)
            words.append(WordToken(text=w_txt, start_ms=w_start, duration_ms=w_dur))
        en_full = "".join(w.text for w in words).strip()
        if lyric_idx < len(_SCENE_METADATA):
            scene_key, zh_text, code_str = _SCENE_METADATA[lyric_idx]
        else:
            scene_key, zh_text, code_str = (f"line_{lyric_idx}", en_full, "world.step();")
        entries.append(
            LyricEntry(
                index=lyric_idx,
                scene_key=scene_key,
                start_ms=start_ms,
                duration_ms=dur_ms,
                en_text=en_full,
                zh_text=zh_text,
                code_snippet=code_str,
                words=tuple(words),
            )
        )
        lyric_idx += 1
    return entries


def query_lyric_state(entries: list[LyricEntry], t_ms: int) -> tuple[LyricEntry | None, LyricEntry | None, int]:
    active_idx = -1
    lo, hi = 0, len(entries) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if entries[mid].start_ms <= t_ms:
            active_idx = mid
            lo = mid + 1
        else:
            hi = mid - 1
    if active_idx < 0:
        return None, (entries[0] if entries else None), -1
    curr = entries[active_idx]
    nxt = entries[active_idx + 1] if active_idx + 1 < len(entries) else None
    return curr, nxt, active_idx
