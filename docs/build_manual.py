"""《树枝工坊 BranchCraft 使用说明书》正文。"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor

from manual_base import (
    ACCENT, MUTED, add_page_number_footer, add_field, add_header, bullet, code, figure, h1, h2, h3,
    note, page_break, para, setup_page, setup_styles, set_run_font, step, table,
    M, S, T, H, OUT, BODY_FONT, HEAD_FONT,
)


def cover(doc: Document) -> None:
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("树枝工坊")
    set_run_font(run, HEAD_FONT, 40, bold=True, color=ACCENT)

    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = p2.add_run("BranchCraft")
    set_run_font(r2, "Arial", 18, bold=False, color=RGBColor(0x88, 0x8F, 0xA6))

    p3 = doc.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p3.paragraph_format.space_before = Pt(18)
    r3 = p3.add_run("STM32 团队版本管理工具\n使用说明书")
    set_run_font(r3, HEAD_FONT, 20, bold=True)

    for _ in range(6):
        doc.add_paragraph()

    info = [
        ("文档版本", "v1.0"),
        ("工具版本", "BranchCraft 1.0.0"),
        ("适用系统", "Windows 10 / 11"),
        ("适用对象", "有 STM32 / Keil 基础、没接触过 Git 的学生"),
        ("编写日期", datetime.now().strftime("%Y 年 %m 月 %d 日")),
    ]
    t = doc.add_table(rows=0, cols=2)
    t.alignment = 1
    for k, v in info:
        cells = t.add_row().cells
        p = cells[0].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r = p.add_run(k + "：")
        set_run_font(r, HEAD_FONT, 10.5, color=MUTED)
        p2 = cells[1].paragraphs[0]
        r2 = p2.add_run(v)
        set_run_font(r2, BODY_FONT, 10.5)

    for _ in range(3):
        doc.add_paragraph()
    foot = doc.add_paragraph()
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = foot.add_run("本说明书所有截图均来自真实运行界面")
    set_run_font(r, HEAD_FONT, 9, color=MUTED)


def front_matter(doc: Document) -> None:
    page_break(doc)
    h1(doc, "如何使用本说明书")

    para(doc, "这是一份“照着做就行”的说明书。你不需要先懂 Git，只要按章节顺序操作一次，就能把工具跑起来。")

    h2(doc, "三种查找方式")

    h3(doc, "方式一：用目录跳转（推荐）")
    para(doc, "在 Word / WPS 里打开本文件后，点击菜单栏的“视图 → 导航窗格”（WPS 是“视图 → 导航窗格”或“章节”），"
              "左侧会出现全文章节树。点任意标题，正文立刻跳到对应位置。这是最快的检索方式，不受页码影响。")

    h3(doc, "方式二：用关键词搜索")
    para(doc, "按 Ctrl + F，输入关键词即可全文搜索。常用关键词：")
    table(doc,
          ["你想查的", "搜索这个词"],
          [["怎么建仓库", "新建团队工程"],
           ["怎么提交代码", "保存版本"],
           ["代码怎么给队友", "同步"],
           ["两个人改冲突了", "冲突处理"],
           ["Keil 打不开", "打开工程"],
           ["工程放哪个盘", "存储位置"],
           ["连不上 GitHub", "网络代理"],
           ["报错看不懂", "常见问题"]],
          [6, 8])

    h3(doc, "方式三：用自动目录")
    para(doc, "下一页是自动生成的目录。如果页码显示为占位文字或空白，在目录上点右键 →“更新域”→“更新整个目录”即可刷新。")

    h2(doc, "阅读顺序建议")
    table(doc,
          ["你的情况", "建议阅读"],
          [["完全新手，第一次用", "第一章 → 第二章 → 第三章 → 第四章"],
           ["已经有仓库，只想把代码传上去", "第五章 → 第六章"],
           ["队友已经建好工程，我要加入", "第五章"],
           ["遇到具体问题", "第十章 常见问题"],
           ["想了解原理", "第一章、第九章"]],
          [7, 8])

    note(doc, "本说明书里的按钮名称都用「」括起来，例如「保存版本」，方便你在界面上对照寻找。", "阅读约定")

    page_break(doc)
    h1(doc, "目录")

    para(doc, "先给出按内容查找的索引（不需要更新域，永远可用）：")
    table(doc,
          ["章节", "主要内容"],
          [["第一章  先花五分钟搞懂它在干什么", "三个比喻、界面四块区域、必须建立的三个认知"],
           ["第二章  准备工作：账号与环境", "注册 GitHub、建空仓库、安装 Git / Python、网络代理"],
           ["第三章  第一次启动", "启动方式、填写身份、首页导览"],
           ["第四章  新建团队工程", "向导三步：基本信息 / 模块划分 / 远程仓库；创建后自动做了什么"],
           ["第五章  加入已有工程", "克隆队友的仓库、克隆完成后的状态"],
           ["第六章  日常使用", "打开工程、保存版本、同步、看时间轴、按模块筛选、回退"],
           ["第七章  冲突处理", "冲突何时发生、三种处理方式、「两份都保留」的效果、两层保险"],
           ["第八章  设置项逐条说明", "身份、当前工程、存储位置、代理、模块编辑器"],
           ["第九章  团队协作规范", "分工方式、每日节奏、提交信息写法、五条公约、打标签"],
           ["第十章  常见问题", "13 个高频问题与解决步骤"],
           ["附录 A  命令速查", "每个按钮对应的 Git 命令"],
           ["附录 B  工程里都有什么文件", "哪些文件该提交、哪些该忽略"],
           ["附录 C  备份与恢复", "打包与还原命令"],
           ["附录 D  术语表", "常见名词的通俗解释"]],
          [6.5, 9])

    para(doc, "下面是自动目录，带页码：")
    p = doc.add_paragraph()
    add_field(p, r'TOC \o "1-3" \h \z \u', "（在此处右键 → 更新域 → 更新整个目录）")
    for run in p.runs:
        set_run_font(run, BODY_FONT, 10.5)

    note(doc, "目录是自动域。首次打开若只看到一行提示文字，右键 → 更新域即可生成完整目录和页码。", "提示")


def chapter1(doc: Document) -> None:
    page_break(doc)
    h1(doc, "第一章  先花五分钟搞懂它在干什么")

    h2(doc, "1.1 一句话版本")
    para(doc, "树枝工坊把 Git 包装成了一棵树：树干是你整个工程，树枝是各个模块，"
              "每次保存都会在树上留下一个带说明的节点，随时能回到过去任何一个节点。")

    h2(doc, "1.2 三个比喻")
    table(doc,
          ["比喻", "对应到工具里"],
          [["游戏存档", "每次「保存版本」= 存一次档，附带说明；「回退」= 读档"],
           ["快递物流", "「同步」= 先收货（拉别人的），再发货（推自己的）"],
           ["共享文档的修订历史", "但更强：多个人可以同时改，最后由人来决定冲突怎么合"]],
          [5, 10])

    h2(doc, "1.3 界面总览")
    para(doc, "打开任意工程后，主界面分成四块：")
    table(doc,
          ["区域", "作用"],
          [["顶部栏", "返回、工程名、当前分支、待保存提示、远程状态、成员名，以及「同步」「打开工程」「保存版本」三个主按钮"],
           ["左侧「树枝」", "列出所有模块和各自的节点数；点某个模块可以只看它的历史"],
           ["中间「时间轴」", "工程的主线。每个圆点是一次保存，伸出去的彩色短线表示这次改动属于哪个模块"],
           ["右侧「版本报告」", "显示选中节点的功能说明、时间轴、成员、改动文件，以及「回退到这个版本」"]],
          [4, 11])
    figure(doc, H / "03-时间轴.png", "图 1-1  真实工程的界面（以《茉莉花水培监测系统》为例）")

    h2(doc, "1.4 你需要建立的三个认知")
    bullet(doc, "保存是本地操作，断网也能保存；只有点「同步」才会联网。")
    bullet(doc, "保存必须写说明，因为半年后你只会记得“那天改过”，不会记得“改了为什么”。")
    bullet(doc, "回退不会删掉历史，它本身也是一次新的保存，随时能再回来。")


def chapter2(doc: Document) -> None:
    page_break(doc)
    h1(doc, "第二章  准备工作：账号与环境")

    para(doc, "这一章做完，你的电脑就具备了跑工具的全部条件。已经有 GitHub 账号和 Git 的同学可以跳到 2.4。")

    h2(doc, "2.1 注册 GitHub 账号")

    note(doc, "GitHub 的界面会不定期改版。如果下面的按钮位置和你看到的不一样，用浏览器的 Ctrl+F 搜按钮文字即可。", "说明")

    h3(doc, "2.1.1 注册步骤")
    step(doc, 1, "用浏览器打开 https://github.com/signup 。")
    step(doc, 2, "在第一个输入框填邮箱。建议用常用且能收信的邮箱（Gmail、Outlook、QQ 邮箱都可以，QQ 邮箱偶尔收不到验证码，可到垃圾箱找）。")
    step(doc, 3, "设置密码。GitHub 的要求是：至少 15 个字符；或者 8 个字符且同时包含数字和小写字母。")
    step(doc, 4, "设置用户名（Username）。这是你仓库地址的一部分，规则是：只能用英文字母、数字和连字符 -，不能以连字符开头或结尾，最长 39 位。建议用“姓名拼音 + 数字”，例如 zhangsan2026。")
    step(doc, 5, "完成人机验证（拼图或点选），点「Create account」。")
    step(doc, 6, "去邮箱收一封来自 GitHub 的邮件，把里面的 8 位验证码填回去。")
    step(doc, 7, "选择套餐时选「Free（免费）」，不需要付费。")
    step(doc, 8, "完成后你会进入 GitHub 首页，右上角出现你的头像，说明账号可用了。")

    h3(doc, "2.1.2 这个账号后面会用到哪")
    table(doc,
          ["用途", "在哪里用"],
          [["存放工程代码（远程仓库）", "创建空仓库后，把仓库地址粘到工具的「远程仓库」里"],
           ["身份识别", "每次提交会记录你的名字和邮箱，队友能看出是谁改的"],
           ["推送授权", "第一次推送时浏览器会弹授权页，点一次「Authorize」即可，之后自动记住"]],
          [6, 9])

    h3(doc, "2.1.3 建一个空仓库")
    step(doc, 1, "登录后点右上角的「+」，选「New repository」。")
    step(doc, 2, "Repository name 填仓库名，例如 stm32-car。只能用英文、数字、连字符、下划线。")
    step(doc, 3, "Description 可留空。")
    step(doc, 4, "可见性选「Private（私有）」，代码只有你自己和你邀请的人能看。课程设计、毕设建议一律选私有。")
    step(doc, 5, "下面的「Add a README file」「Add .gitignore」「Choose a license」全部不要勾。")
    step(doc, 6, "点「Create repository」。")
    step(doc, 7, "新页面里点绿色的「Code」按钮，选「HTTPS」，复制那一串地址，形如 https://github.com/你的用户名/仓库名.git 。")

    note(doc, "仓库地址必须复制完整，包括结尾的 .git。粘到工具里之后，工具会自动识别。", "易错点")

    h3(doc, "2.1.4 关于密码和令牌")
    para(doc, "GitHub 早在 2021 年就取消了“用登录密码推送代码”。你有两种方式通过验证：")
    bullet(doc, "浏览器授权（推荐，工具默认走这条路）：第一次推送时弹出一个「Connect to GitHub」窗口，点「Sign in with your browser」，在浏览器里点「Authorize」即可。")
    bullet(doc, "个人访问令牌（PAT）：在 GitHub 的 Settings → Developer settings → Personal access tokens 里生成，当作密码使用。注意令牌等同密码，不要发给任何人。")

    h2(doc, "2.2 备选：用 Gitee 代替 GitHub")
    para(doc, "如果学校网络实在连不上 GitHub，可以用码云 Gitee（https://gitee.com）。注册流程类似，"
              "建仓后同样复制 HTTPS 地址。本工具对两者一视同仁，任何 Git 远程仓库都能用。")

    h2(doc, "2.3 安装 Git（必需）")
    step(doc, 1, "打开 https://git-scm.com/download/win ，下载 64 位安装包。")
    step(doc, 2, "一路下一步即可，安装选项保持默认（尤其是要把 Git 加入 PATH）。")
    step(doc, 3, "安装完成后按 Win+R 输入 cmd，敲 git --version，能看到版本号就成功了。")

    note(doc, "如果提示“不是内部或外部命令”，说明没加进 PATH。重装一次，或者手动把 C:\\Program Files\\Git\\cmd 加到系统变量 Path 里。", "排错")

    h2(doc, "2.4 安装 Python（必需）")
    step(doc, 1, "打开 https://www.python.org/downloads/ ，下载 3.9 以上版本（3.11 已验证）。")
    step(doc, 2, "安装第一屏一定要勾选「Add python.exe to PATH」，再点 Install Now。")
    step(doc, 3, "装完在 cmd 里敲 python --version 验证。")

    h2(doc, "2.5 准备你的 Keil 工程")
    bullet(doc, "工程里应该有一个 .uvprojx 文件（Keil 5）或 .uvproj（Keil 4），工具靠它来「打开工程」。")
    bullet(doc, "建议提前把编译产物（Objects、Listings 目录）留给 .gitignore 处理，不要手动提交。")
    bullet(doc, "如果工程里已经有 .git 目录，说明之前初始化过 Git，工具会走“接入已有仓库”的流程，不会破坏历史。")

    h2(doc, "2.6 网络：国内用户的常见坑")
    para(doc, "国内直连 GitHub 时，浏览器能打开网页，但 git 命令经常报错：")
    code(doc, "fatal: unable to access 'https://github.com/...': Recv failure: Connection was reset")
    para(doc, "这是因为代理只对浏览器生效，git 没走代理。解决办法：")
    step(doc, 1, "打开工具 → 「设置」→「使用习惯与网络」→「网络代理」。")
    step(doc, 2, "点「用系统代理」，工具会自动读出你电脑上的代理地址（例如 http://127.0.0.1:7897）。")
    step(doc, 3, "点「保存」。之后工具里所有 git 操作都会走这个代理。")

    note(doc, "这里只影响本工具，不会改你系统的 git 全局配置，也不会影响别的软件。", "说明")


def chapter3(doc: Document) -> None:
    page_break(doc)
    h1(doc, "第三章  第一次启动")

    h2(doc, "3.1 启动方式")
    table(doc,
          ["文件", "用途"],
          [["启动.bat", "正常使用，双击即可。首次会自动检查并安装界面依赖 PyQt5"],
           ["调试启动.bat", "出问题时用，会保留控制台窗口，能看到报错信息"],
           ["打开演示工程.bat", "打开内置的模拟工程，用来熟悉界面"],
           ["打开时间轴演示.bat", "打开一个 14 个版本、5 个模块的演示工程，用来看时间轴效果"]],
          [6, 9])

    h2(doc, "3.2 填写成员身份")
    para(doc, "第一次启动会要求填名字和邮箱。这两个信息会写进每一次保存记录，队友才知道是谁改的。")
    figure(doc, M / "10-首次启动-身份.png", "图 3-1  首次启动的身份设置", 11)
    bullet(doc, "名字：建议填真名或常用昵称，会显示在时间轴上。")
    bullet(doc, "邮箱：建议和 GitHub 账号一致，便于和远程提交对应上。")
    bullet(doc, "填完点「开始使用」。工具会同时写入 Git 的全局配置，所以你在命令行里提交也是同一个身份。")

    h2(doc, "3.3 首页")
    para(doc, "首页有三个区域：欢迎语、两个入口卡片、最近的工程。")
    figure(doc, S / "01-首页.png", "图 3-2  首页")
    bullet(doc, "「新建团队工程」：从零开始，或把已有代码接入管理。")
    bullet(doc, "「加入已有工程」：队友已经建好了，你克隆一份到本地。")
    bullet(doc, "「最近的工程」：点卡片直接打开上次的项目。")
    bullet(doc, "右上角「设置」：改身份、存储位置、代理、模块划分。")


def chapter4(doc: Document) -> None:
    page_break(doc)
    h1(doc, "第四章  新建团队工程（组长做一次）")

    para(doc, "这一章走完，你就有了一个自带规则、自带模块划分、已经推到 GitHub 的工程仓库。")

    h2(doc, "4.1 第一步：基本信息")
    figure(doc, S / "02-向导-基本信息.png", "图 4-1  向导第 1 页：基本信息")
    step(doc, 1, "首页点「新建团队工程」。")
    step(doc, 2, "填「工程名称」，例如 循迹小车。这个名字显示在软件里，之后能改。")
    step(doc, 3, "填「团队名称」，例如 STM32 一队，会写进 README。")
    step(doc, 4, "填「工程目录」。有两种方式：点「浏览」选文件夹；或者直接在输入框里粘路径，例如 D:\\STM32\\循迹小车。目录还不存在也没关系，工具会问你一句然后自动创建。")
    step(doc, 5, "确认「编译软件」是 Keil MDK。工具会自动探测 UV4.exe 的位置；如果显示为空，点「自动检测」或手动指定。")
    step(doc, 6, "「工程文件」下拉框会自动列出目录里的 .uvprojx，选主工程那个。")
    step(doc, 7, "点「下一步」。")

    note(doc, "如果选的目录里已经有 .git，工具会提示“这个目录已经是 Git 仓库”，点「是」即可接入，不会丢历史。", "说明")

    h2(doc, "4.2 第二步：划分模块（树枝）")
    figure(doc, S / "03-向导-模块划分.png", "图 4-2  自动识别出来的模块")
    para(doc, "工具会扫描目录，按文件夹猜出一组模块。每一行是一个模块，三列分别是名称、颜色、匹配路径。")
    table(doc,
          ["操作", "做法"],
          [["改名", "双击「模块名称」列直接改，例如把 Motor 改成 电机驱动"],
           ["改颜色", "点颜色块，在弹出的取色器里选一个"],
           ["改匹配路径", "双击第三列。可以写目录（Drivers/Motor），也可以写通配符（Drivers/*/src/*.c），多个用英文逗号分隔"],
           ["加模块", "点「＋ 添加模块」"],
           ["删模块", "选中行后点「删除选中」"],
           ["重新识别", "点「↻ 自动识别」，会按当前目录重新扫描"]],
          [3.5, 11.5])

    note(doc, "匹配路径决定“改了哪些文件算这个模块的改动”。建议按文件夹划分，一个模块对应一个人的地盘，冲突最少。", "关键概念")

    h2(doc, "4.3 第三步：远程仓库")
    figure(doc, S / "04-向导-远程仓库.png", "图 4-3  粘贴仓库地址")
    step(doc, 1, "把第二章复制下来的仓库地址粘进输入框。")
    step(doc, 2, "暂时没有仓库也可以留空，之后在设置里补。")
    step(doc, 3, "点「创建工程」。")

    para(doc, "接下来工具在后台自动完成这些事，你只需要等几秒：")
    bullet(doc, "git init，主分支 main")
    bullet(doc, "写入适合 Keil 的 .gitignore（Objects、*.uvguix.*、*.hex 等一律排除）")
    bullet(doc, "写入 .gitattributes（统一换行符，防止整文件“假改动”）")
    bullet(doc, "生成 README.md 和 docs/团队约定.md")
    bullet(doc, "写入模块划分 .gitbranch/config.json（会提交，队友共享）")
    bullet(doc, "做第一次提交，并推送到远程")

    h2(doc, "4.4 创建完成")
    figure(doc, S / "05-工程页-刚建好.png", "图 4-4  刚建好的工程，时间轴上已有第一个节点")
    para(doc, "时间轴上出现第一个节点「初始化: 创建工程仓库与团队规则」，说明仓库已经可用。"
              "接下来就可以按第六章的日常流程使用了。")

    h2(doc, "4.5 把队友拉进来")
    step(doc, 1, "在 GitHub 仓库页面点「Settings」→「Collaborators」→「Add people」。")
    step(doc, 2, "输入队友的 GitHub 用户名或邮箱，发送邀请。")
    step(doc, 3, "队友在邮箱里点接受邀请。")
    step(doc, 4, "把仓库地址发到群里，让队友按第五章加入。")


def chapter5(doc: Document) -> None:
    page_break(doc)
    h1(doc, "第五章  加入已有工程（队员做一次）")

    h2(doc, "5.1 克隆到本地")
    figure(doc, S / "12-加入已有工程.png", "图 5-1  加入工程对话框")
    step(doc, 1, "首页点「加入已有工程」。")
    step(doc, 2, "把组长给你的仓库地址粘进「仓库地址」。")
    step(doc, 3, "选「放到哪个文件夹下」，一般放 D 盘或 E 盘的空目录。")
    step(doc, 4, "「文件夹名称」会自动从地址里解析出来，可以改。")
    step(doc, 5, "点「克隆并打开」。第一次可能需要十几秒。")

    h2(doc, "5.2 克隆完成后")
    figure(doc, S / "13-克隆后打开.png", "图 5-2  克隆完成后直接看到全部历史")
    para(doc, "克隆完成后工具会自动打开工程，并且：")
    bullet(doc, "所有历史版本都在时间轴上，包括组长的初始化提交。")
    bullet(doc, "模块划分跟着仓库一起下来了，不需要重新配置。")
    bullet(doc, "如果设置了自动打开，Keil 会被直接拉起并载入工程。")

    note(doc, "克隆只是“拿了一份完整副本”，包括全部历史。以后改代码、保存、同步，都在这份副本上进行。", "说明")


def chapter6(doc: Document) -> None:
    page_break(doc)
    h1(doc, "第六章  日常使用：改代码 → 保存 → 同步")

    para(doc, "这是你每天重复最多的流程，只有三步：打开工程、改代码、保存版本。")

    h2(doc, "6.1 打开工程")
    bullet(doc, "从首页「最近的工程」点卡片。")
    bullet(doc, "进了工程页之后，点顶部「打开工程」，会用 Keil 打开对应的 .uvprojx。")
    bullet(doc, "如果设置里开了「打开工程时自动启动编译软件」，打开工程的瞬间 Keil 就会弹出来。")

    note(doc, "找不到 Keil 时，工具会问你一次 UV4.exe 在哪，选一次之后记住。", "排错")

    h2(doc, "6.2 保存版本")
    figure(doc, S / "06-有改动了.png", "图 6-1  改完代码，左下角显示待保存文件数")
    step(doc, 1, "改完一段代码（建议每完成一个小功能就保存一次，不要攒一天）。")
    step(doc, 2, "点右上角「保存版本」，或左下角「保存这次改动」。")

    figure(doc, S / "07-保存版本对话框.png", "图 6-2  保存对话框")
    step(doc, 3, "上半部分是这次改动的文件，按模块分组。默认全选；不想提交的文件取消勾选即可。")
    step(doc, 4, "在「功能说明」里写一句人话：做了什么、为什么。例如“增加串口 DMA 接收，解决大数据量丢包”。这句是必填的。")
    step(doc, 5, "「树枝」会自动列出这次涉及的模块，不需要你选。")
    step(doc, 6, "「时间轴」自动填当前系统时间，只读。")
    step(doc, 7, "如果这次动了多个模块，可以勾上「按模块分开记录」——每个模块各生成一个独立节点。")
    step(doc, 8, "点「保存并同步」。")

    table(doc,
          ["按钮", "含义"],
          [["保存并同步", "本地存一份，然后拉取队友的、再推自己的。日常用这个"],
           ["仅保存到本机", "只存本地，不联网。适合还没调通、不想让队友看到时"],
           ["保存后自动同步", "勾上后每次保存都自动推送；不想每次都推就取消"]],
          [4.5, 10.5])

    note(doc, "保存成功会提示快照编号，例如“已保存 2 个节点”。如果这次改了多个模块且勾了拆分，节点数就是模块数。", "结果")

    h2(doc, "6.3 同步")
    para(doc, "「同步」做三件事：先把远程的新版本拉下来，需要时自动合并，最后把自己的推上去。")
    figure(doc, S / "10-同步后.png", "图 6-3  同步后时间轴出现队友的节点")
    bullet(doc, "每天早上开工前点一次，把队友的改动拿到手。")
    bullet(doc, "每天收工前点一次，把自己的改动给出去。")
    bullet(doc, "顶部会显示「↓ N 个新版本可同步」或「↑ N 个版本未推送」，一眼知道差多少。")

    h2(doc, "6.4 看时间轴")
    h3(doc, "6.4.1 怎么读")
    figure(doc, T / "02-时间轴放大.png", "图 6-4  时间轴：树干 + 树枝")
    table(doc,
          ["元素", "含义"],
          [["中间竖线", "树干，整个工程的主线"],
           ["树干上的圆点", "一次保存（一个版本）"],
           ["彩色横线伸出去的点", "这次改动属于哪个模块，颜色对应左侧列表"],
           ["每行文字", "「模块: 功能摘要」、快照号 · 作者 · 时间"],
           ["带 🏷 的节点", "打过标签的版本，例如 v1.0-校赛"]],
          [5, 10])

    h3(doc, "6.4.2 按模块筛选")
    step(doc, 1, "点左侧「树枝」里的任意模块。")
    step(doc, 2, "时间轴只显示这个模块参与过的版本，标题右侧出现“只看「电机驱动」”。")
    step(doc, 3, "点「全部版本」恢复。")
    figure(doc, T / "05-只看电机驱动.png", "图 6-5  只看「电机驱动」这条树枝")

    h3(doc, "6.4.3 看某次改动的报告")
    figure(doc, S / "09-版本报告详情.png", "图 6-6  右侧版本报告")
    step(doc, 1, "点时间轴上任意一个节点。")
    step(doc, 2, "右侧显示：功能说明、所属模块、时间轴（保存时间）、成员、这次改动的文件清单。")
    step(doc, 3, "点「复制」可以把整份报告复制到剪贴板，粘贴到周报里。")

    h2(doc, "6.5 回退到历史版本")
    figure(doc, S / "14-回退后.png", "图 6-7  回退后的状态")
    step(doc, 1, "在时间轴上点中要回到的那个版本。")
    step(doc, 2, "点右侧「回退到这个版本」。")
    step(doc, 3, "弹窗确认后，工作区会被恢复成那一版的内容。")

    note(doc, "回退不是删历史：它会生成一个新的节点「回退: 恢复到…」。所以退错了，再点一次回退回去就行。", "重要")

    para(doc, "回退时要注意两点：")
    bullet(doc, "那一版之后新增的文件会被删掉（这是“回到过去”的应有之义）。")
    bullet(doc, "当前没保存的改动会丢失，回退前先存一次或确认不要。")


def chapter7(doc: Document) -> None:
    page_break(doc)
    h1(doc, "第七章  两个人改了同一行：冲突处理")

    para(doc, "这是新手最怕、但必然遇到的场景。工具的处理原则是：不自动替你选，也不丢弃任何一边。")

    h2(doc, "7.1 什么时候会冲突")
    bullet(doc, "你和队友都改了同一个文件的同一行。")
    bullet(doc, "一个人改了文件，另一个人删了这个文件。")
    para(doc, "只要改动的位置不重叠，Git 会自动合并，不会打扰你。")

    h2(doc, "7.2 处理步骤")
    figure(doc, S / "15-冲突处理.png", "图 7-1  冲突处理界面：左右对照")
    step(doc, 1, "点「同步」后，如果发生冲突，会弹出这个界面而不是报错。")
    step(doc, 2, "左侧是冲突文件清单，右侧是「我的版本」和「对方的版本」两栏对照。")
    step(doc, 3, "选中文件后，从三个按钮里选一个（见下表）。")
    step(doc, 4, "所有文件都处理完，「完成合并并同步」才会变成可点。")
    step(doc, 5, "点它，工具会提交合并记录并推送。")

    table(doc,
          ["按钮", "结果", "什么时候用"],
          [["用我的", "这个文件整个采用你本机的内容", "确定自己这版是对的"],
           ["用对方的", "整个采用远程仓库那边的版本", "队友那版更新更全"],
           ["两份都保留", "原文件放你的版本，对方的另存为「文件名.对方版本.后缀」，两个都提交", "还没想好，先都不丢"]],
          [3, 8, 4.5])

    figure(doc, S / "16-冲突已处理.png", "图 7-2  处理完所有文件，可以完成合并")
    figure(doc, S / "17-冲突合并后.png", "图 7-3  合并完成后，时间轴上出现汇合节点")

    h2(doc, "7.3 两份都保留之后，仓库长什么样")
    code(doc,
         "Drivers/Motor/motor.c              ← 你的版本\n"
         "Drivers/Motor/motor.对方版本.c      ← 队友的版本，原样保留")
    para(doc, "两个文件都在仓库里，你可以用 Keil 或记事本打开对照。决定合并完，把「.对方版本.c」删掉再保存一次即可。")

    h2(doc, "7.4 两层保险")
    bullet(doc, "合并开始前，工具会自动打一个「备份/合并前-时间戳」分支，指向你合并前的状态。")
    bullet(doc, "点「放弃这次合并」可以立刻回到合并前的样子，两边提交都还在。")

    note(doc, "冲突本身不是错误，它只是工具在问“这一行你要哪个答案”。真正危险的是不敢提交、把改动全攒在本地。", "心态")


def chapter8(doc: Document) -> None:
    page_break(doc)
    h1(doc, "第八章  设置项逐条说明")
    figure(doc, M / "12-设置面板.png", "图 8-1  设置面板", 11)

    h2(doc, "8.1 我的身份")
    para(doc, "名字和邮箱。改完保存后，会同时写入 Git 的全局配置，所以命令行提交也用这个身份。")

    h2(doc, "8.2 当前工程")
    table(doc,
          ["项目", "说明"],
          [["编译软件", "点「自动检测」找 UV4.exe，或手动「浏览」指定"],
           ["工程文件", "相对工程根目录的 .uvprojx 路径，点「打开工程」时用它启动"],
           ["远程仓库", "GitHub / Gitee 的仓库地址，改完保存即生效"],
           ["编辑模块（树枝）…", "打开模块编辑器，改名称、颜色、匹配路径"]],
          [5, 10])

    h2(doc, "8.3 存储位置")
    figure(doc, T / "06-存储位置设置.png", "图 8-2  存储位置设置")
    bullet(doc, "「默认工程目录」：新建工程、克隆工程默认放在这里。建议改成空间大的盘，例如 D:\\STM32。")
    bullet(doc, "当前工程一行会显示实际路径和占用空间，方便判断放哪个盘。")
    bullet(doc, "「移动到新位置…」：把整个工程连同 .git 历史搬到别的盘，历史一条不丢，搬完自动切到新位置。")

    note(doc, "仓库本身通常只有几 MB 到几十 MB，真正占地方的是 Keil 的 Objects 编译产物——那些本来就不进仓库。", "说明")

    h2(doc, "8.4 使用习惯与网络")
    table(doc,
          ["项目", "说明"],
          [["打开工程时自动启动编译软件", "勾上后，打开工程会自动拉起 Keil。不喜欢被打断就取消"],
           ["网络代理", "填 http://127.0.0.1:7897 这类地址；点「用系统代理」自动读取电脑上的代理设置"]],
          [6, 9])

    h2(doc, "8.5 模块编辑器")
    figure(doc, M / "11-模块编辑.png", "图 8-3  模块编辑器")
    bullet(doc, "三列分别是模块名称、颜色、匹配路径。")
    bullet(doc, "「＋ 添加模块」新增一行；「↻ 自动识别」按当前目录重新扫描；「删除选中」删掉多余模块。")
    bullet(doc, "保存后立即生效，下一次保存版本就会按新划分归类。")

    h2(doc, "8.6 支持哪些 IDE")
    para(doc, "版本管理本身与 IDE 无关——Git 只看文件夹里的文件。整个工具里**只有「打开工程」这一个按钮**依赖 IDE，"
              "所以即使你的 IDE 不在支持列表里，其余功能也完全可用。")
    table(doc,
          ["IDE", "下拉可选", "工程文件识别", "自动探测程序", "说明"],
          [["Keil MDK (uVision)", "✅", "*.uvprojx / *.uvproj", "✅", "开箱即用"],
           ["IAR EWARM", "✅", "*.ewp / *.eww", "❌ 需指定一次", "浏览到 IarIdePm.exe"],
           ["STM32CubeMX", "✅", "*.ioc", "❌", "手动指定"],
           ["VS Code", "✅", "*.code-workspace", "✅", "手动指定也可"],
           ["其他（ADS / CLion / Eclipse…）", "✅", "手动填或留空", "❌", "留空则用文件夹路径启动"],
           ["不自动打开", "✅", "—", "—", "版本管理照常用"]],
          [4.5, 2.2, 3.6, 2.6, 3.6])

    para(doc, "如果你的 IDE 是 Arm Development Studio（ADS）这类 Eclipse 内核的工具：")
    step(doc, 1, "「编译软件」下拉选「其他 IDE（ADS / CLion / Eclipse…，手动指定）」。")
    step(doc, 2, "「软件路径」点「浏览…」，选到 IDE 的启动程序（例如 armds_ide.exe 或 eclipse.exe）。")
    step(doc, 3, "「工程文件」可以留空——留空时，点「打开工程」会把整个工程文件夹作为参数传给 IDE。")
    step(doc, 4, "如果希望精确到某个工程文件，就在「工程文件」里填相对路径，例如 proj/.cproject。")

    note(doc, "自动探测只对 Keil 和 VS Code 生效。其他 IDE 第一次需要手动指定路径，之后会记住。", "说明")


def chapter9(doc: Document) -> None:
    page_break(doc)
    h1(doc, "第九章  团队协作规范")

    h2(doc, "9.1 分工：按文件分，不按功能分")
    para(doc, "这是减少冲突最有效的一招。")
    table(doc,
          ["分法", "例子", "结果"],
          [["按文件夹分（推荐）", "A 管 Drivers/Motor，B 管 Drivers/Comm，C 管 App", "各人有各人的地盘，冲突极少"],
           ["按功能分（不推荐）", "A 做前进后退，B 做转向", "两人都要改电机、通信、主程序，天天冲突"]],
          [4.5, 6.5, 4.5])

    h2(doc, "9.2 每天的节奏")
    table(doc,
          ["时间", "动作"],
          [["早上开工", "点「同步」，把队友昨晚的改动拉下来"],
           ["完成一个小功能", "点「保存版本」，写清楚功能说明"],
           ["中午 / 收工前", "再点一次「同步」"]],
          [4, 11])

    h2(doc, "9.3 提交信息的写法")
    table(doc,
          ["类型", "用于", "例子"],
          [["feat", "新功能", "增加 PWM 死区配置"],
           ["fix", "修 bug", "修复串口中断里调用 printf 导致卡死"],
           ["docs", "只改文档", "补充接线说明"],
           ["refactor", "重构，不改功能", "把电机驱动拆成两个文件"],
           ["chore", "杂活", "统一源码编码为 UTF-8"]],
          [3, 5, 8])

    para(doc, "工具会自动在提交信息前加上模块名，所以你只要把「功能说明」写清楚就行。")

    h2(doc, "9.4 五条团队公约")
    bullet(doc, "每次保存必须写功能说明，不写“update”“修改”。")
    bullet(doc, "每天至少同步两次：开工一次，收工一次。")
    bullet(doc, "不要提交编译产物（Objects、*.hex、*.uvguix.*）。")
    bullet(doc, "改同一个文件前，先在群里说一声，避免同时改同一行。")
    bullet(doc, "每个能演示的版本打一个标签，例如 v1.0-校赛。")

    h2(doc, "9.5 打标签标记比赛版本")
    code(doc, 'git tag -a v1.0-校赛 -m "校赛演示版"\ngit push origin v1.0-校赛')
    para(doc, "打完标签，时间轴上那个节点会带 🏷 标记，任何时候都能一键回到比赛现场的那份代码。")


def chapter10(doc: Document) -> None:
    page_break(doc)
    h1(doc, "第十章  常见问题")

    qa = [
        ("打开软件提示“没有找到 Git”",
         "安装 Git for Windows（https://git-scm.com/download/win），装完重启工具。安装时保持默认选项，确保勾选加入 PATH。"),
        ("克隆或推送很慢、最后报 Connection was reset",
         "国内直连 GitHub 常被重置。到「设置 → 使用习惯与网络 → 网络代理」，点「用系统代理」再保存。"),
        ("推送时弹出 Connect to GitHub 窗口",
         "这是正常的授权流程。点「Sign in with your browser」，在浏览器里登录并点「Authorize」，之后工具会记住，不用再点。"),
        ("提示“远程仓库有你本地没有的新提交”",
         "点「同步」即可，工具会自动合并。有冲突会弹冲突处理界面。"),
        ("提示“文件夹不是空的”，克隆失败",
         "换成空文件夹，或改一个文件夹名。工具不会覆盖已有文件。"),
        ("Keil 没有被自动打开",
         "确认「设置 → 当前工程 → 编译软件」里的路径正确；或临时关掉再打开一次「打开工程」。工具探测不到时问你一次，选 UV47.exe 所在位置。"),
        ("保存后 Keil 编译报错，说找不到头文件",
         "检查工程目录是不是被搬过。如果在设置里用过「移动到新位置」，重新打开工程即可；路径是相对的，不需要改配置。"),
        ("不小心把 Objects 提交进去了",
         "在工程目录执行：git rm -r --cached Objects，然后保存一次版本。之后 .gitignore 会继续挡住它。"),
        ("时间轴上一个节点都没有",
         "说明这个仓库还没有任何提交。点「保存版本」存一次就会有了。"),
        ("点某个模块显示 0 个节点",
         "说明还没有任何一次保存涉及这个模块的文件。改一次该目录下的代码，保存后节点就会出现。"),
        ("回退之后队友的代码不见了",
         "回退是按“那个时间点的整体状态”恢复的，队友后续的改动自然不在其中。再点一次「同步」把远程的版本拉回来即可。"),
        ("想两个人同时用一台电脑",
         "不建议共用。每个人应该有自己的 Windows 账户，或者至少各自有自己的仓库副本，否则凭据和身份会串。"),
        ("仓库能直接用 VS Code 打开吗",
         "可以。工具只是给 Git 套了层界面，仓库本身是标准 Git 仓库，VS Code、GitHub Desktop、命令行都能用。"),
    ]
    for q, a in qa:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        run = p.add_run("Q：" + q)
        set_run_font(run, HEAD_FONT, 10.5, bold=True, color=ACCENT)
        pa = doc.add_paragraph()
        pa.paragraph_format.left_indent = Cm(0.5)
        r2 = pa.add_run("A：" + a)
        set_run_font(r2, BODY_FONT, 10.5)


def appendix(doc: Document) -> None:
    page_break(doc)
    h1(doc, "附录 A  命令速查（想进阶时看）")
    para(doc, "工具里的每个按钮都对应一条 Git 命令。知道它们，出问题时你能看懂网上的答案。")
    code(doc,
         "git status                      # 看当前有哪些改动\n"
         "git add -A                      # 把改动放进暂存区\n"
         "git commit -m \"说明\"            # 存一次档\n"
         "git log --oneline --graph       # 看历史（带分支图）\n"
         "git fetch                       # 看看远程有没有新东西\n"
         "git merge origin/main           # 把远程合并进来\n"
         "git push                        # 推到远程\n"
         "git tag -a v1.0 -m \"说明\"       # 打标签\n"
         "git checkout <快照号>            # 临时看看某个版本\n"
         "git reflog                      # 后悔药：找回被删的提交")

    page_break(doc)
    h1(doc, "附录 B  工程里都有什么文件")
    table(doc,
          ["文件 / 目录", "作用", "是否提交"],
          [["具体源码目录", "你的代码", "✅"],
           [".gitignore", "告诉 Git 哪些东西永远别管", "✅"],
           [".gitattributes", "统一换行符 / 标记 GBK 源码", "✅"],
           [".gitbranch/config.json", "模块划分，队友共享", "✅"],
           ["README.md", "工程说明、环境要求", "✅"],
           ["docs/团队约定.md", "团队分工与公约", "✅"],
           ["Objects/、Listings/", "Keil 编译产物", "❌ 自动忽略"],
           ["*.uvguix.用户名", "个人窗口布局", "❌ 自动忽略"],
           ["*.hex、*.axf", "生成的固件", "❌ 自动忽略"]],
          [5, 8, 3])

    page_break(doc)
    h1(doc, "附录 C  备份与恢复")
    h2(doc, "C.1 为什么还要单独备份")
    para(doc, "Git 本身就能回退，但它保护不了两件事：误删整个 .git 目录、磁盘损坏。"
              "所以在做危险操作（搬迁、大规模改造）之前，建议再打一个压缩包。")
    h2(doc, "C.2 打包备份")
    code(doc, 'tar -czf "E:\\备份\\工程_%date%.tar.gz" -C "你的工程目录" .')
    para(doc, "Windows 10 以上自带 tar 命令。压缩包包含 .git，所以历史也在里面。")
    h2(doc, "C.3 恢复")
    code(doc, 'mkdir 还原目录\ntar -xzf "备份文件.tar.gz" -C 还原目录')
    para(doc, "解压出来的就是完整的工程，直接用工具打开即可。")

    page_break(doc)
    h1(doc, "附录 D  术语表")
    table(doc,
          ["术语", "通俗解释"],
          [["仓库（Repository）", "被 Git 管理的文件夹，里面有 .git"],
           ["提交 / 快照（Commit）", "一次保存，包含全部文件的当时状态 + 说明 + 作者 + 时间"],
           ["分支（Branch）", "一条独立的时间线。本工具默认只用 main"],
           ["主干（main）", "默认分支，永远保持能编译、能演示"],
           ["远程（Remote）", "GitHub / Gitee 上的那份仓库"],
           ["克隆（Clone）", "把远程仓库完整复制到本地"],
           ["暂存区", "提交前的“购物车”，决定这次提交包含哪些文件"],
           ["冲突（Conflict）", "同一个文件的同一行，两边给了不同答案"],
           ["合并（Merge）", "把两条时间线合成一条"],
           ["标签（Tag）", "给某个版本贴的永久名字，例如 v1.0"],
           ["推送（Push）", "把本地提交传到远程"],
           ["拉取（Pull）", "把远程提交取回本地并合并"]],
          [5, 10])

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(24)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("—— 全文完 ——")
    set_run_font(run, HEAD_FONT, 10, color=MUTED)


def main() -> int:
    doc = Document()
    setup_page(doc)
    setup_styles(doc)

    section = doc.sections[0]
    add_header(section, "树枝工坊 BranchCraft · 使用说明书")
    add_page_number_footer(section, "树枝工坊使用说明书")

    cover(doc)
    front_matter(doc)
    chapter1(doc)
    chapter2(doc)
    chapter3(doc)
    chapter4(doc)
    chapter5(doc)
    chapter6(doc)
    chapter7(doc)
    chapter8(doc)
    chapter9(doc)
    chapter10(doc)
    appendix(doc)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT))
    print("已生成:", OUT)
    print("大小:", round(OUT.stat().st_size / 1024 / 1024, 2), "MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
