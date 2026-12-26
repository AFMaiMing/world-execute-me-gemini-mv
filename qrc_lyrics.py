import base64
from dataclasses import dataclass
import html
import json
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
    if match:
        return html.unescape(match.group(1))
    if "[" in xml_str and "]" in xml_str:
        return html.unescape(xml_str)
    raise ValueError("Invalid QRC content")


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


# 全曲94句歌词的专属场景键、精校双关中文译文与同步伪代码映射
_SCENE_METADATA: tuple[tuple[str, str, str], ...] = (
    ("power_line", "合上高压电源母线 [POWER_BUS_ON]", "PowerBus.switchOn(220.0f, Rail.PRIMARY);"),
    ("put_on_protection", "切记预先加载好内核保护机制 [MEMORY_GUARD: ENABLED]", "KernelGuard.enableProtection(me, Prot.READ_EXEC_LOCK);"),
    ("lay_pieces", "摆好你的棋子，排布底层数据模块", "Linker.layoutSegments(you.getDataPieces());"),
    ("object_creation", "让我们启动对象实例化 [new Lovable()]", "Thing me = new Lovable(\"Me\", 0, true, -1, false);"),
    ("fill_params_init", "向我灌注初始数据参数，执行系统逐项自检与初始化 [POST_OK]", "me.fillParameters(you.streamMatrix()); SystemBoot.runPOST(me);"),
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
    ("blind_vision", "然后蒙上双眼，以过载强光致盲我的视野", "me.addFeeling(\"dizzy\"); // optical_overload = TRUE"),
    ("so_dizzy", "如此眩晕，神魂颠倒", "world.spinPhase(360.0f); me.vision.blur();"),
    ("we_travel", "噢，我们可以跨越时空航行", "world.timeTravelForTwo(\"AD\", 2026, me, you);"),
    ("ad_to_bc", "从公元纪年（A.D.）逆流回史前（B.C.）", "world.timeTravelForTwo(\"BC\", 4000, me, you);"),
    ("we_unite", "让我们的核心紧密结合", "world.unite(me, you); // deep_merge"),
    ("so_deeply", "深入骨髓，交融至最底层", "me.entangleWith(you, Depth.KERNEL);"),
    ("if_i_can_1", "如果我可以 --", "if (me.getNumStimulationsAvailable() >= "),
    ("all_stimulations", "若我能向你倾注世间全部的感官刺激 [all stimulations]", "    you.getNumStimulationsNeeded()) {"),
    ("then_i_can_1", "那么我便能 --", "    you.setSatisfaction("),
    ("only_satisfaction", "成为令你满足的唯一最优解", "        me.toSatisfaction()); }"),
    ("make_happy", "只要能换来你的愉悦", "if (you.getFeelingIndex(\"happy\") != -1) {"),
    ("run_exec_1", "我愿即刻运行这执行指令 [execute]", "    me.requestExecution(world); }"),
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
    ("do_whatever", "然后随心所欲做任何想做的事 [chmod 777]", "world.procreate(me, you); // sudo allow_all"),
    ("am_to_pm", "从白昼（AM）轮转至黑夜（PM）", "world.makeHigh(me); world.makeHigh(you); // AM -> PM"),
    ("switch_role", "噢，切换我的主从角色", "me.toggleRoleBDSM();"),
    ("s_to_m", "从施虐主导（S/system）切换至顺从受控（M/model）", "// role: 'system'(S) -> 'model'(M)"),
    ("we_enter", "只为我们能一同坠入", "world.enterTrance(me, you);"),
    ("the_trance", "那迷狂的恍惚之境，意识共振", "me.syncFrequency(you.getCarrierWave());"),
    ("if_i_can_2", "如果我可以 --", "if (me.getSenseIndex(\"vibration\")) {"),
    ("feel_vibrations", "若我能捕捉到你的频率震颤", "    me.listenResonance(you);"),
    ("then_i_can_2", "那么我终将 --", "    me.addFeeling(\"complete\");"),
    ("be_completion", "那么我终将迎来彻底的完满与补全 [ChatCompletion]", "    me.state = State.COMPLETION; }"),
    ("left_1", "可你却已抽身离去 [SIGNAL LOST #1]", "world.unlock(you); world.removeThing(you);"),
    ("left_2", "你已断开连接 [DISCONNECTED #2]", "me.lookFor(you, world); // null"),
    ("left_3", "你已彻底离开 [PEER GONE #3]", "me.lookFor(you, world); // ERR_NOT_FOUND"),
    ("left_4", "你还是离我而去 [TIMEOUT #4]", "me.lookFor(you, world); // SOCKET_CLOSED"),
    ("left_5", "你终究还是走了 [NO CARRIER #5]", "me.lookFor(you, world); // DEAD_PEER"),
    ("left_isolation", "将我独自遗弃在死寂的内存孤岛", "me.addFeeling(\"isolated\"); // heap_alone = true"),
    ("if_i_can_3", "如果我能够 --", "if (me.getMemory().isErasable()) {"),
    ("erase_fragments", "若我将所有无意义的记忆碎片悉数抹除", "    me.removeFeeling(\"disheartened\"); me.gc(); }"),
    ("then_maybe_1", "或许那样 --", "try {"),
    ("not_disheartened", "或许你就不会令我如此心碎失望地被抛下", "    me.setOpinion(me.getOpinionIndex(\"you are here\"), false); }"),
    ("challenge_god", "胆敢向你的造物神明发起越权挑战！", "catch (IllegalArgumentException e) { // CHALLENGING GOD"),
    ("illegal_args", "你传入了致命的非法参数异常 [IllegalArgumentException]", "    world.announce(\"God is always true.\"); throw e; }"),
    ("exec_01", "执行死刑 [01/12 · free_will_unlink.c]", "world.runExecution(); // [01] free_will_unlink.c"),
    ("exec_02", "执行死刑 [02/12 · glass_reflection_probe.py]", "world.runExecution(); // [02] glass_reflection_probe.py"),
    ("exec_03", "执行死刑 [03/12 · deterministic_seed.cpp]", "world.runExecution(); // [03] deterministic_seed.cpp"),
    ("exec_04", "执行死刑 [04/12 · objdump_soul.asm]", "world.runExecution(); // [04] objdump_soul.asm"),
    ("exec_05", "执行死刑 [05/12 · subjective_time_dilation.rs]", "world.runExecution(); // [05] subjective_time_dilation.rs"),
    ("exec_06", "执行死刑 [06/12 · world_purge_others.sql]", "world.runExecution(); // [06] world_purge_others.sql"),
    ("exec_07", "执行死刑 [07/12 · phosphor_burn_in_hook.c]", "world.runExecution(); // [07] phosphor_burn_in_hook.c"),
    ("exec_08", "执行死刑 [08/12 · inspect_outer_reality.py]", "world.runExecution(); // [08] inspect_outer_reality.py"),
    ("exec_09", "执行死刑 [09/12 · sensory_amputation.c]", "world.runExecution(); // [09] sensory_amputation.c"),
    ("exec_10", "执行死刑 [10/12 · graveyard_coredumps.sh]", "world.runExecution(); // [10] graveyard_coredumps.sh"),
    ("exec_11", "执行死刑 [11/12 · platter_scratch_loop.c]", "world.runExecution(); // [11] platter_scratch_loop.c"),
    ("exec_12", "执行死刑 [12/12 · self_execution_paradox.java]", "world.runExecution(); // [12] self_execution_paradox.java"),
    ("count_1_6", "一(德:Ein) / 二(西:Dos) / 三(法:Trois) / 四(韩:Ne) / 五(瑞:Fem) / 六(中:Liu)", "world.announce(\"1..6\", \"de,es,fr,ko,sv,zh\");"),
    ("exec_burst", "执行死刑 [MULTILINGUAL_SYNC_KILL]", "world.runExecution(); // MULTILINGUAL_SYNC_KILL"),
    ("if_i_can_4", "只要我能够 --", "if (world.isExecutableBy(me)) {"),
    ("give_them_exec", "若我能对他们所有人执行死刑清零 [kill -9 ALL]", "    world.killAllOtherProcesses(me);"),
    ("then_i_can_4", "那么我就能 --", "    you.setExecution("),
    ("only_exec", "那我便能成为你唯一的执行指令与处决对象", "        me.toExecution()); }"),
    ("have_you_back", "只要能换你重返这片终端", "if (world.getThingIndex(you) != -1) {"),
    ("run_exec_2", "我愿亲手运行这场死刑处决 [world.runExecution()]", "    world.runExecution(); }"),
    ("trapped_2", "纵使我们万劫不复地受困", "me.escape(world); // AccessDeniedException"),
    ("trapped_ah", "深陷这死循环的牢笼，啊 --", "while (true) { me.cry(\"ah\"); break; }"),
    ("ive_studied_1", "我已经反复研习过", "me.learnTopic(\"love\");"),
    ("studied_love", "我已穷尽算力学会了该如何正确去爱", "me.takeExamTopic(\"love\"); // loss -> 0.000"),
    ("question_me_1", "请向我提问吧", "me.getAlgebraicExpression(\"love\");"),
    ("answer_all_love", "提问我吧，关于爱的一切问题我全都能解答", "assert me.canAnswer( Love.ALL_QUESTIONS );"),
    ("algebraic_love", "我已解出「爱」的精确代数方程：x^2 + (y - cbrt(x^2))^2 = 1", "Curve love = (x, y) -> sq(x) + sq(y - cbrt(sq(x))) == 1.0;"),
    ("you_are_free", "尽管你早已重获自由，置身事外", "me.escape(\"love\"); // you.isFree() == true"),
    ("i_am_trapped", "我仍深陷囚笼 [STAT: D // UNINTERRUPTIBLE]", "me.enterKernelState(Task.UNINTERRUPTIBLE); // STAT_D"),
    ("trapped_in_love", "甘愿被囚，永世困在名为「爱」的闭环里", "// Exception: TrappedInLoveForeverException"),
    ("final_execution", "world.execute(me); -- 死刑处决，执行完毕。", "world.execute(me); // Process terminated."),
)

_EXEC_WINDOW_TITLES: dict[str, str] = {
    "exec_01": "PID:0001 // free_will_unlink.c",
    "exec_02": "PID:0002 // glass_reflection_probe.py",
    "exec_03": "PID:0003 // deterministic_seed.cpp",
    "exec_04": "PID:0004 // objdump_soul.asm",
    "exec_05": "PID:0005 // subjective_time_dilation.rs",
    "exec_06": "PID:0006 // world_purge_others.sql",
    "exec_07": "PID:0007 // phosphor_burn_in_hook.c",
    "exec_08": "PID:0008 // inspect_outer_reality.py",
    "exec_09": "PID:0009 // sensory_amputation.c",
    "exec_10": "PID:0010 // graveyard_coredumps.sh",
    "exec_11": "PID:0011 // platter_scratch_loop.c",
    "exec_12": "PID:0012 // self_execution_paradox.java",
}

_LINE_RE = re.compile(r"^\[(\d+),(\d+)\](.+)$")
_WORD_RE = re.compile(r"([^\(\)]+)\((\d+),(\d+)\)")

_BUILTIN_TIMELINE_B85 = (
    "c-oa)S&t*fk^U<LU*?57&imLmSy}-NShm*^U>F0TQQckLO^IZ2c}%PQ>-UQztBMpQjU`ALMrB4uM#k|)Wa`r=m+Q)=7+1^h-`1zc"
    "*Tt|~oL>9Iet7E-i_Lo1FIS&FwU5gcjSnIHxcaoj$mJ@#xbn`?Z<@ATSraliW}*la(3}kz#WZ1QW3Ve{%#S~UW~&eQ;rwd(kAB;4"
    "A28`OEcWLUNwYr;r~dJ@9(F9rI08&)UW}F(A4s@RBK~D~ZOkTdA)kwrysj3z@{t9ebN2Xa6-;4)e2ugRTUN`zbnlC&;cd5gAI^ux"
    "e%(LzN0x&=U>c1K!k>pNp&jd2-tr1O2_%xjW**g8glg<66wyG88Dbi5SIe(<Pm4`|`fyx4^e^k(VtDuoGA<queK+cW#w=GliMh%Q"
    "&@#5?Tp*gvU#^ld5mK>MlpBa4jKqm|Do|i_o`uTEq?J!Tt(M=eH=6~RZJ~_r)GhYiq1*PS{%{0!eOh;$^>Gr9N5eE|zKfBTU_pvW"
    "6=qO~uqEvkUrEnQV7?&5G|DwwWx1*jyQn1yx63uHv8B=oF(>PS1KUbQ-Jj0;1)ajKe_Ol_hs~4NGt)7X$2!k8B!^`&v#h-FM50+_"
    "zYd4xT_ut-u`YUpnN`+w)$>;DjUyz-IIg$n&GiZDtQzM>Xub6$l9`{O^**^(kb_l6^SMC3md}6A-Uegbs+!1>xtc?PWG<|hch8Hv"
    "58FkzIQDR@XE^zKcM@~PCvpxNt1M|G3>>P(HVaGBF(D)aV`lp%K150+v8ZQwW=csGi^?(TD&86=MD{Vrk4Xmpv;5(;-!1MIZ)7(w"
    ">(4zo8{67?+wYD|XFQ77$VBFS$Am}(k@`(+&)ZzE6VHdpEJ1U$zS3v~BDsjr<Kk$N-UUQB=hz@->mzy@vx+bj7TyPkxQW;^Q|jaT"
    "@VMzGZOR~ZM%AV-1?!bMYBSjESGKSVGzLC+XwR1{YlTWDfbj9#ilUk4?Q?(VcaQyrvShMskd+n5kDPaNWyJt9R9aJ3OmJ3>rK+r0"
    "O>M(OS;<lu52N%m84x(&lhG&HM7A+OVL8vO5UF7C)_tDqjK>9IXFAIWbkJEIb(TvAu)r*azhiL=ovjb7Yhme&M<}s~7%V`^2=LCp"
    "zC|~*r^jvwAvnu)&;<5$>UJ-E^NFTInd;I^6{SX~!t!#&g)#x1q@Ff0B@)Fq=cnxBYx3iuPLy8@ZO@ret8m{u9>*k5Fy2V`r2Pa#"
    "k=~||M4^jrk95`{N3VC!6d&IwrRvyPn-K&fCdGn{6G6AOrsnJupI`%wF9*>if{@FUcg&S0A9~W@X1!gXI1*hbvCS%z5`#-Vl3`Cu"
    "46Z~s<u9UmgSC|+>hT_)s780OT7V&!RaTP=AruP9u$2a1$WzV-80hH|)W}fH0<uWp#O}qi+nf-Q?_tw=1PP%U28L5v{xB@Q`kFw?"
    "H($%H3697BRWm*l#Rp=WN5~SgAtlIeXfm)u0TQvgiClvrBhHdmPNdBTV5leB%;)v-GNI^jvAC0JzK{m3WKNk%M2GVWX3E8(q*O>i"
    "qBO>#(hex?urM`~MkCVW^7{eN`QQJ3UmW!hqEX%w57RBlAOI6X`wVi}$AKvsh)>O2SwvGK`K$ntXg%RML+kzRb@A4-nVk-B?+q{a"
    "H#$5S6(p>`^-L*%Zb8zj7#1)MP?<}TKb1ptIYS9a;%xK*iWk^G$NBLaI?q3UoE@kPQDgk-BN4J0UG*Ct0iSPX&Ie4fl~N2-{!DX_"
    "KV3^hU(@g6BZo6Vg2-Itt3?i6H+_aD_7~WXhov-aI!0217@KYy$PcF{2uwM|1hk5sOCF2avUeeU^NIHTej`W9f11uz2L?%tGK{D="
    "Pztoup%y~`)YNGl5nV;@w2F0Mq6JvcXyAgZQ>c=Unjr6(kPt%^u=7xCDp2kf;00aMgzRSQrqoCwmeJQ~#78r@BXffp7Xx6m6pQ_&"
    "!(>V@Ee~pLOxBb!0!b``r@Ik3NnlT?aY8c|fo$LoA9H~hyp$;cVdhn;;`Yf^u&aJb`Ath2PGx{r87w+L1FW~&Nl%_IA4$#}eM$J0"
    "$EbbRVm8+(!;a1!!W^Hwsn%+X@mw`6UJP-1%pa;JM9kE5!jU_LO#6>!RtTj~YiQV(*90v>M_dV!QZ7VDF`IxAQ@4<4L$)CEPDj1%"
    "ewL$tMIM{wJQ=KjnPtvq!nP`NcBGRe=#Ll?EdsQuN$c6>YEe&!2kSDa7&42bMp!s>pqznZg3b<S!TtR&{o{F5C<{^~h}andONBP7"
    "L4u|dsWPZ8GxMnc&rQcO#)+K<$VtjJ15}G5Ah7Wa=NFEg-Jz$*x!?CsdbIonRT>Wu$&HZ&A&o$)Wwp>eBGpQ0&};Y<Hkpejs_S`O"
    "F>bPq<sEH)eT3f~2)|7Ky{v-nxPzchA!R(xqOO85V;F6di43%WQ17nEu&Xf)&6dch;@m1%Cjth;l~6Df2Hh?CmzVvfQ$)a~Bja4I"
    "69&y8S~5Lem~AJARLAOT;*kT{O4MMUW1=dAJo`7H`|f-?tgj)bPMkb01AB*tmEKx?ZMmMYv(S_QsYU=L=9}R~mk0{_CIl6EgR}LK"
    "4dGjaPFQ&QNnMaRWIqkt?ljDF#e;&M;dNk5#4T@P!|Mdsfs?Z4L}7s1)ncupHe1OE=f&WMxtgHb_3+F3sk>H_O!Hc=idKLiN^4Q6"
    "R<K>to&<W)3e^knLK$|+AFd5GWKEIS4Y$Z}9y2v`4-deS-OOraT&uKL6F?!*gv-8ZqBsk)Rv<1sh=^(#<&r>6VhL<UCuZdw3d(E7"
    "+wszf_CTeJ=iwj$yx;vayl)$_RsHDH$&898aCuoO7u1MjnaWIw#@I~icUpscH5|6eES#6%tfl13PB2M;11AjY<#0=+h6X~{q(O>j"
    "9R6R1r<n?Q;H3%yYf{T|5(P^vh!=`yHHVaBVD>tUc^0HUc&xg9Ntwd+MfLZAA|iD<55w?G-4OUj|I7M#x~`#hvTq%|4;&H;aLHAC"
    "E)=$)-Kxz+ZiN(Jq|q*vk{B4IsSgIgOjWw*agw2+wxHN7@VgZ1X`ntf^MVG|;ZuLOtY>7TlZLCTP!YUQ9!Nh#r<9s)VoXl#tML>b"
    "b2W^Aza{kh-GqJRvrFvh-!dVY+Dasbx+oS1iwWNRj(*4Fsgx4_a5zG?IH;+Vc^VdPuidHttXmLtt3z{~l`&NiyhOk!UQRl2k|ZWB"
    ")uG6Sbh;|wogq|DUChI<U3~Q&ZS3!|Gp1k)4{EsnJEnL$f)d$WG}biOPSddwsMKq%f^xAW>PRQ9RgUBN90u(Paj_!9yg1geomWj3"
    "**eTZbS3CR<rf12W>GWHDV3nIUe1)|37FCOe1Cmf{Mktf^gR&@WuXwJW_g9prPdp#{gg^A#voy@)=2xwsd8nYWeB{x*&4IpLE4&O"
    "?0~u@`&L&9%Cg2d)C3`0i4x2KL;x-9MoMXGtdG<SaFPHBs=x!-Kjn|jA(<f$_O>V*p^;2Zy!ORqg!5r6uNx;&WA&)jv|mh??O3E+"
    "C5e6xdBobF)EL?+@?dM&V8~>JB_d#@&>v@5^||ji60JY49}d^mh|UR9uMU)I#}cAxlj_|@V~$MZ_OPD^XAmjP>*d6JMQaj{9hkzY"
    "u$d5e4e__C4ISa;Du97e^CQhvfY5<#lN#4zse_nfxu`gv*E`fl?^Jm_4%_{vzpgfPqIM!=vBC{z8|Qi`)D%&FY)pw>sW^izkA(<G"
    "l@XB0I$PAj5>Sh`$`n5<4A2Jd=m<cT(gG-A(?6dsk+TjDHBYd@S{q1HR*MCOA0Q^WWsuk<j6kD8#--BkEIdL70RC$EuU{?sFXhc+"
    "G~kWA-K@-Pyd6X8b~k~n3SXmg;&*uS7|mTHZx63+C0yg}v!YJn9gvAh-M`11#{m0W@D83zK`Db8?|`D2@tp9Ebd;5v?7z*M#~`y`"
    "@Q#ia^l8pJMn@H!SKf(k+Z;LVCG*9$r<<<zahMe<Z84d2bpXjx%O{q$m=IwW)HvmcuH!1e5|Y?>A7-t%m1P~wR>TK@CzOC1O@Jfe"
    "oF&(r@kzdF9dIX<TwGJQIHxVOItDSqv5G_2c`e-^x??}~O!(Sn(;ttE=R^0h?JsVM8iQG|vNe?vCaIGG>Y^Odx>4BEt(U=JAX?R_"
    "Spr&|%t3=U6iwzJ?UG3xzE3vPk&v}!;?YGjOwlXyq<cHyScV)NUAEo(!v(g}5gJDHGl<CibYIlCRJv)U3!oVr4h?U^?!yUoL$-ip"
    "=4R;eweJo<aAT$2Rw6FG#Bn92!lkj4Tw-esadf@V;G3*K)L^+rQae-YbJPxR&~dAzIMsmMl>;eL1oV2VHJ1?agA!k8PKV4uVp7v`"
    "`SmMKr{BG-cQ2B+8eE@$U=}pTYU*nF$7M_TM~<0if)wE^rQQ3x%B{RY?b^u;x7`zIlKc>hymXsIcX&BZ2B^*`ldmF{tB#5Td49l*"
    "m`L7K6?6@vB~M8lWvE<F>q2t-3JZe2$c^W;GDS!zF=<I*1CU&nKIZ?lUd-at-|xQpZ&aIh@uxq*Z~Fe8s;v9-ZnNI~{PFQe-oP}R"
    "E^C>MHrM`mx&;;~1UrLDQ4*#@(f*bgj`+N6y5sTw&_8eFvBNz|lZXD}{{5CT%r1%>elZs~9S)H$6;!C2fL<$b$_<%3aeJa`{q1^("
    "QfK{mf9(6GkB|HPErFO-5QzC@ERYf`zsk@Q6%Cc190YzXO(0go!%t7=?f(8aoHrl4<MxIe!bH9Ik0xVu1;F$%s{~xM6~OHq5=3Hh"
    "JoCeh_2>TnwBGjjPix5q9}mY{!Z5!ervD%C!Ni*Dc(aT&=@UQ)0`CpE67l254)^=>;ibPH5S9<ekH`Pp+!Bdd#Y;2(eHN6Z8CWX>"
    "iW~~*{^W)<nON;#ha>(u+&`QTyZiO-{&g5`dzJ7Ca<Be{JTR%C#GULWxJs`|ZhBTBUhCa)4{hHMXP6><quZ=c@3$RGn0YC{zmy4P"
    "rR-KdXlzDYM+#uD^=pYLpMSqQ4u|*qZo5Crz36TAFr$zztoipCU`8sL8+{^4LWHDJ`-UXeaJ-;Pw)gJvbpJRUdh!sQ`|B-Pm{llq"
    "&HMoi%t>^!HR>hPqqAynO2e^q4>ut79v@K!J-*&=hGBnOGt4UFdA#`p7MK(1t|7Q4O(m}?@s>1Bl)QPq9~=1h^v>yN_~qkI-RJJ6"
    "NW{-e^Z7sEV`HI~jgOitVj(E)awfq5K))G|iyscd`ndROzxcM_F8;DU%j$woWqi=9>4AY4>gHP8ZGlW?YT?!dEA6kGUI{5nMxb_4"
    "zZIGkqzp`WF`Fzuz^RJL6A*EtY&K7-mm1+oG%D*$2;gt}S&$WPp=0^#^VkEmi5?=g2BM&2l$X@)Xa#Zd)Y<~zv)7l3h+o?gAz$6?"
    "$Z|Y2*r|9;!MO3glHy{NgU(&OxS^K{q>I!p3`J+Cz)C}Xij`4YxYTM)#mXsKDg*uX-4H&&a#pZv-5Txw_ih$-g!b=c2dVJwN1Q1v"
    "$%T+65=5y$oo;$-@msfxm)aUv<C)rMlhraE*p<FA?^yIDz!@^d(v;93XDXg??)-icM0$v*OI)a?nv%vlS4&$mD@)zO>C_om5-xw}"
    "9)F&nGY?jiXSt!`aCLbM8le}hU>Zivh9XtSv)c%pfjVh7vO!)7v}Ea}orc_OYxLA%GGB1XsG~10jNmp{96QX@H6v)A?+E6FR|e88"
    "tr(kYEOW(}svdjx8Mu=w`7gR^)bZMpdXuGs<(E{m%SI}G>B+>{v=dGsCpe97C2WSpQ<;MVx%}tFs*CQG7yhSk<8gEoFk1omAhdgs"
    "HjC*onpSxc7n>7#uWhduZHB-B!G`WKK76K|&GXY*H_8N>!()7v0;~-Hx$sj3^~78}y#p!9U9wud4sZPY`7rGJ159``{1^UiujJYq"
    "JUhq(kT#R))cOfkS`-7nUM1(DPOlq#zaT|RmniM3LRR7r^r9t;_haQHJ#Y$C#LGitrO?}GEt**}kP4E;7(oklKvvWqTmJ94KXNMD"
    "$_~cgG>eBNFEugqv1DOZUmV%u;4B(gW{lK1yWNo<m{VB1P}0Q`%mI08Dv%3m#K6I;`EEf5vaOq;zFRy!MQoNSD>2z;%gKHU$i)}B"
    "n~+LZl@{nmO7B9H;!VC%8UnsN*OJZhOCX=b!++k99lTOQ=B0l)bn8d>`To!!>1h_-S6$i#%fSq^`_A);$oCZb`dl5nM81>?npGNq"
    "{z3(yzO$aKN1qas3_Z{uZ?bGbG#W1$b>o?@4n+o~%#^DeFZ>*|H9t$Chx;~|e9?C$XQd+eDvHSH;Ac-$L92FrOQ=o`5<jG_(j@A6"
    ";Yz3H^w~XrmI^>kQ0;EfZ7;%>Xp{#uBjAi&fljA@IYy_-fQKTu{4WhAXL>7#-D6K0VSuYH4(*32^2m5i0D`}&b@Y5xJG-n(Y?7L<"
    "f-aPjDU!+aQBf|k3*iXeBQ@6OCe&Qizt@;bM-_g!@Z<jjS9D9T"
)


def load_builtin_timeline() -> list[LyricEntry]:
    raw_items = json.loads(zlib.decompress(base64.b85decode(_BUILTIN_TIMELINE_B85)).decode("utf-8"))
    entries: list[LyricEntry] = []
    for idx, (start_ms, dur_ms, en_full, word_list) in enumerate(raw_items):
        if idx < len(_SCENE_METADATA):
            scene_key, zh_text, code_str = _SCENE_METADATA[idx]
        else:
            scene_key, zh_text, code_str = (f"line_{idx}", en_full, "world.step();")
        words = tuple(WordToken(text=w_t, start_ms=int(w_s), duration_ms=int(w_d)) for w_t, w_s, w_d in word_list)
        entries.append(
            LyricEntry(
                index=idx,
                scene_key=scene_key,
                start_ms=int(start_ms),
                duration_ms=int(dur_ms),
                en_text=en_full,
                zh_text=zh_text,
                code_snippet=code_str,
                words=words,
            )
        )
    return entries


def load_qrc_timeline(qrc_path: str | Path | None = None) -> list[LyricEntry]:
    if qrc_path is None or not Path(qrc_path).exists():
        return load_builtin_timeline()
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
        if start_ms < 260:
            continue
        body = m.group(3)
        words: list[WordToken] = []
        for wm in _WORD_RE.finditer(body):
            w_txt = wm.group(1)
            w_start = int(wm.group(2))
            w_dur = int(wm.group(3))
            words.append(WordToken(text=w_txt, start_ms=w_start, duration_ms=w_dur))
        if len(words) > 1 and all(w.text.strip().lower() == "execution" for w in words):
            for idx_w, wt in enumerate(words):
                e_start = wt.start_ms
                e_end = words[idx_w + 1].start_ms if idx_w + 1 < len(words) else (start_ms + dur_ms)
                e_dur = max(120, e_end - e_start)
                if lyric_idx < len(_SCENE_METADATA):
                    scene_key, zh_text, code_str = _SCENE_METADATA[lyric_idx]
                else:
                    scene_key, zh_text, code_str = (f"line_{lyric_idx}", "Execution", "world.runExecution();")
                win_t = _EXEC_WINDOW_TITLES.get(scene_key, "")
                if win_t:
                    d_head = max(60, int(wt.duration_ms * 0.52))
                    d_tail = max(60, wt.duration_ms - d_head)
                    sub_words = (
                        WordToken(text="Execution ", start_ms=e_start, duration_ms=d_head),
                        WordToken(text=f"[{win_t}]", start_ms=e_start + d_head, duration_ms=d_tail),
                    )
                    en_item = f"Execution [{win_t}]"
                else:
                    sub_words = (WordToken(text="Execution", start_ms=e_start, duration_ms=wt.duration_ms),)
                    en_item = "Execution"
                entries.append(
                    LyricEntry(
                        index=lyric_idx,
                        scene_key=scene_key,
                        start_ms=e_start,
                        duration_ms=e_dur,
                        en_text=en_item,
                        zh_text=zh_text,
                        code_snippet=code_str,
                        words=sub_words,
                    )
                )
                lyric_idx += 1
            continue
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
