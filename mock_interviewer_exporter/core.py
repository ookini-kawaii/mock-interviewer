from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import os
import re
from typing import Iterable

from .follow_up_answers import FOLLOW_UP_ANSWERS


SECTION_ALIASES: dict[str, tuple[str, ...]] = {
    "work_experience": ("工作经历", "工作经验", "职业经历", "任职经历", "experience", "work experience"),
    "project_experience": ("项目经历", "项目经验", "projects", "project experience"),
    "skills": ("技能", "技能栈", "专业技能", "技术栈", "skills", "technical skills"),
    "education": ("教育背景", "教育经历", "学历", "education"),
    "awards": ("荣誉", "奖励", "奖项", "awards", "honors"),
    "summary": ("自我评价", "个人简介", "简介", "summary", "profile"),
    "internship": ("实习经历", "internship"),
    "other": ("校园经历", "社团经历", "证书", "certificates", "activities"),
}

SECTION_ORDER = [
    "work_experience",
    "project_experience",
    "skills",
    "education",
    "awards",
    "summary",
    "internship",
    "other",
]

GENERIC_FOLLOW_UPS = {
    "work_experience": [
        "这个经历里你个人最核心的贡献是什么？",
        "如果复盘一次，你会先改哪一步？",
        "这段经历最能体现你的哪项能力？",
    ],
    "project_experience": [
        "这个项目最难的技术点是什么？",
        "你怎么验证方案真的有效？",
        "如果需求再来一次，你会怎么重构？",
    ],
    "skills": [
        "你在真实项目里怎么用到这些技能？",
        "你最熟练和最薄弱的技能分别是什么？",
        "如果给你一周时间，你会如何补强这部分能力？",
    ],
    "education": [
        "学校经历对你现在目标岗位的帮助体现在哪里？",
        "你在学习阶段最能说明学习能力的一件事是什么？",
    ],
    "awards": [
        "这个结果是怎么拿到的？",
        "你觉得里面最值得复用的方法是什么？",
    ],
    "summary": [
        "你会怎么把这段自我评价讲得更具体？",
        "哪个经历最能支撑这段判断？",
    ],
    "default": [
        "能把这个点展开说得更具体吗？",
        "当时你是怎么做决策的？",
        "结果是怎么验证的？",
    ],
}

STOPWORDS = {
    "的", "了", "和", "是", "在", "与", "及", "对", "为", "我", "你", "他", "她", "它",
    "the", "and", "for", "with", "from", "that", "this", "been", "will", "can",
    "工作", "项目", "经历", "技能", "教育", "背景", "简历", "负责", "以及", "通过",
}

GENERIC_TITLE_LINES = {
    "工作经历",
    "工作经验",
    "项目经历",
    "项目经验",
    "技能",
    "技能栈",
    "专业技能",
    "技术栈",
    "教育背景",
    "教育经历",
    "荣誉",
    "奖励",
    "自我评价",
    "个人简介",
    "实习经历",
    "校园经历",
    "证书",
}


@dataclass(frozen=True)
class QuestionBlock:
    kind: str
    topic: str
    question: str
    answer: str
    follow_ups: list[str]
    context: str | None = None


TOPIC_BANK = [
    {
        "topic": "VLAN",
        "aliases": ("vlan", "虚拟局域网"),
        "question": "我看你专业技能里面写着会 VLAN 划分，你可以和我说说 VLAN 的作用是什么，为什么企业网络里要划分 VLAN 吗？",
        "answer": "VLAN 的核心作用是把二层广播域做逻辑隔离。企业里不同部门、业务或安全等级的终端如果都放在同一个二层网络里，广播范围会变大，故障和攻击也容易横向扩散。划分 VLAN 后，可以减少广播影响范围，也方便后续用三层网关、ACL 或防火墙做访问控制。回答时可以结合项目说：我在 eNSP 园区网络里按业务区域划分 VLAN，再通过三层交换或单臂路由实现跨 VLAN 通信。",
        "follow_ups": ["Access 口和 Trunk 口有什么区别？", "跨 VLAN 通信有哪些实现方式？", "如果同 VLAN 不通，你会怎么排查？"],
    },
    {
        "topic": "OSPF",
        "aliases": ("ospf", "动态路由"),
        "question": "你简历里写了 OSPF 动态路由配置，你说说 OSPF 的基本工作原理，以及它和静态路由相比有什么优势？",
        "answer": "OSPF 是链路状态路由协议，路由器之间会建立邻居关系，交换链路状态信息，形成 LSDB，然后用 SPF 算法计算最优路径。相比静态路由，OSPF 更适合规模稍大的网络，因为拓扑变化后可以自动收敛，不需要手工逐条改路由。面试时可以补一句：在园区网络项目里，OSPF 适合汇聚层和核心层之间维护三层可达性，减少后期调整网络时的人工配置成本。",
        "follow_ups": ["OSPF 建邻需要满足哪些条件？", "OSPF 的 Area 0 有什么作用？", "OSPF 路由不生效你会看哪些命令？"],
    },
    {
        "topic": "NAT",
        "aliases": ("nat", "地址转换", "地址转"),
        "question": "我看到你项目里配置了 NAT，你能讲讲 NAT 的原理吗？源 NAT 和目的 NAT 分别解决什么问题？",
        "answer": "NAT 的本质是修改报文中的 IP 地址或端口，让私网地址可以访问公网，或者让公网用户访问内网服务。源 NAT 常见于内网访问互联网，把内网源地址转换成公网出口地址；目的 NAT 常见于服务器映射，把公网地址或端口映射到内网服务器。结合项目可以说：我在出口位置配置 NAT，让不同 VLAN 的内网终端可以通过统一出口访问外网，同时配合 ACL 限制哪些网段可以访问。",
        "follow_ups": ["NAPT 和静态 NAT 有什么区别？", "NAT 会对哪些协议造成影响？", "NAT 配了但不能上网，你怎么排查？"],
    },
    {
        "topic": "ACL",
        "aliases": ("acl", "访问控制"),
        "question": "你写到做过 ACL 访问控制。你可以说说 ACL 匹配规则的基本思路，以及基础 ACL 和高级 ACL 的区别吗？",
        "answer": "ACL 是按照规则对流量进行匹配，再决定允许或拒绝。基础 ACL 主要基于源 IP 匹配，粒度比较粗；高级 ACL 可以匹配源/目的 IP、协议类型、源/目的端口等，适合更细的访问控制。回答时可以结合简历：在园区网络里，我会把 ACL 放在靠近流量源或关键边界的位置，用高级 ACL 控制不同 VLAN 对互联网或内部资源的访问。",
        "follow_ups": ["ACL 一般部署在入方向还是出方向？", "规则顺序为什么重要？", "如何避免 ACL 把正常业务误拦掉？"],
    },
    {
        "topic": "DHCP",
        "aliases": ("dhcp", "自动分配"),
        "question": "你简历里写了 DHCP 自动分配地址，你说说 DHCP 获取地址的完整过程是什么？",
        "answer": "DHCP 常见过程可以概括为 Discover、Offer、Request、ACK。客户端先广播 Discover 找 DHCP 服务器，服务器返回 Offer 提供地址，客户端用 Request 确认选择，服务器 ACK 后地址正式生效。真实网络里还要关注地址池、网关、DNS、租期，以及跨网段时是否配置 DHCP Relay。结合你的项目，可以说无线和有线终端通过不同 VLAN 获取地址，地址池和网关要和 VLAN 规划对应。",
        "follow_ups": ["跨 VLAN 获取 DHCP 地址要怎么做？", "客户端拿不到地址你怎么排查？", "DHCP 地址冲突可能是什么原因？"],
    },
    {
        "topic": "STP/MSTP",
        "aliases": ("stp", "mstp", "生成树", "环路"),
        "question": "你项目里提到 MSTP 和环路保护。你说说 STP 为什么存在，MSTP 相比 STP/RSTP 解决了什么问题？",
        "answer": "STP 的作用是防止二层交换网络出现环路。二层环路会导致广播风暴、MAC 地址表震荡和网络不可用。RSTP 提升了收敛速度，MSTP 则允许把多个 VLAN 映射到不同实例，实现不同 VLAN 走不同转发路径，既防环又能提高链路利用率。结合项目可以说：在接入、汇聚、核心三层架构里，我会通过 MSTP 指定根桥，让冗余链路可控地阻塞和切换。",
        "follow_ups": ["二层环路会带来哪些现象？", "根桥怎么选举？", "MSTP 和 VRRP 在高可用里分别解决什么问题？"],
    },
    {
        "topic": "VRRP",
        "aliases": ("vrrp", "网关备份", "主备"),
        "question": "我看你项目里写了 VRRP，你可以讲讲 VRRP 的作用和主备切换机制吗？",
        "answer": "VRRP 用来做网关冗余，把多台三层设备虚拟成一个默认网关。终端只配置虚拟网关 IP，正常情况下 Master 转发流量，Backup 监听状态；Master 故障后 Backup 根据优先级接管，减少单点故障。回答时可以结合园区网：核心或汇聚设备做网关时，用 VRRP 可以保证某台设备故障后终端默认网关不需要手工改。",
        "follow_ups": ["VRRP 的优先级有什么作用？", "VRRP 和 HSRP/网关冗余是一类问题吗？", "主备切换后业务仍不通，你会排查哪里？"],
    },
    {
        "topic": "WLAN/AC+AP",
        "aliases": ("wlan", "ac+ap", "capwap", "无线"),
        "question": "你项目里写了 WLAN 覆盖和 AC+AP，你能说说 AC、AP 和 CAPWAP 分别是什么作用吗？",
        "answer": "AP 负责无线终端接入，AC 负责集中管理多个 AP，比如下发配置、管理 SSID、认证、漫游等。CAPWAP 是 AC 和 AP 之间的控制/数据隧道协议，用来发现、注册和管理 AP。项目里可以这样讲：我在 eNSP 中配置 AC、AP 管理 VLAN、业务 VLAN 和地址池，让无线终端能够通过 AP 接入并自动获取 IP。",
        "follow_ups": ["管理 VLAN 和业务 VLAN 有什么区别？", "AP 注册不上 AC 你怎么排查？", "无线终端能连 SSID 但上不了网可能是什么原因？"],
    },
    {
        "topic": "Eth-Trunk",
        "aliases": ("eth-trunk", "链路聚合", "聚合"),
        "question": "你写到配置了 Eth-Trunk 链路聚合，你说说链路聚合解决什么问题，静态聚合和 LACP 有什么区别？",
        "answer": "链路聚合把多条物理链路绑定成一条逻辑链路，主要解决带宽扩展和链路冗余问题。静态聚合依赖两端手工配置一致，LACP 可以通过协议协商成员链路状态，更利于故障检测和动态调整。项目回答可以落到汇聚到核心之间：用 Eth-Trunk 可以提高上联带宽，也能在单条链路故障时保持业务转发。",
        "follow_ups": ["Eth-Trunk 两端配置不一致会怎样？", "链路聚合能不能让单条流量叠加多条链路带宽？", "你会用哪些命令查看聚合状态？"],
    },
    {
        "topic": "PPPoE",
        "aliases": ("pppoe", "拨号"),
        "question": "你项目中提到 PPPoE 拨号。PPPoE 大概工作在哪一层，常见用途是什么？",
        "answer": "PPPoE 是在以太网上承载 PPP，会话建立后可以完成认证、地址分配和计费等能力，家庭宽带和部分企业出口场景比较常见。面试里不用讲太深，但要说清楚它解决的是接入认证和链路会话管理问题。结合项目可以说：我在出口链路中模拟 PPPoE 拨号，再配合 NAT 实现内网访问互联网。",
        "follow_ups": ["PPPoE 拨号失败你会检查哪些地方？", "PPPoE 和普通静态 IP 出口有什么差别？", "认证通过但不能上网可能是什么原因？"],
    },
    {
        "topic": "TCP/IP",
        "aliases": ("tcp/ip", "tcp", "udp", "协议栈"),
        "question": "我看你专业技能写了熟悉 TCP/IP 协议栈，你说说 TCP 和 UDP 的区别，以及分别适合什么场景？",
        "answer": "TCP 是面向连接、可靠传输，有三次握手、确认重传、流量控制和拥塞控制，适合文件传输、网页、登录等可靠性要求高的场景。UDP 无连接、开销小、时延低，不保证可靠，适合 DNS、语音视频、实时游戏等对时延更敏感的场景。回答可以补一句：排障时我会结合端口、连接状态、抓包结果判断问题在应用层、传输层还是网络层。",
        "follow_ups": ["TCP 三次握手为什么不是两次？", "TCP 四次挥手过程是什么？", "DNS 为什么常用 UDP？"],
    },
    {
        "topic": "OSI 七层模型",
        "aliases": ("osi", "七层", "tcp/ip协议栈"),
        "question": "你网络基础里应该学过 OSI 七层模型，你可以从下到上说一下每层的作用吗？",
        "answer": "OSI 从下到上是物理层、数据链路层、网络层、传输层、会话层、表示层、应用层。面试回答可以抓重点：二层处理 MAC 和交换，三层处理 IP 和路由，四层处理 TCP/UDP 端口和可靠传输，七层处理具体应用协议。真实排障时也可以按层定位：先看物理链路，再看 VLAN/MAC，再看 IP/路由，再看端口和应用。",
        "follow_ups": ["交换机和路由器主要工作在哪几层？", "HTTP 属于哪一层？", "你会怎么按 OSI 模型排查网络不通？"],
    },
    {
        "topic": "HTTP/HTTPS",
        "aliases": ("http", "https", "ssl", "tls"),
        "question": "材料里的面试经常问 HTTP 和 HTTPS。你说说 HTTPS 比 HTTP 多了什么，TLS 大概解决了哪些安全问题？",
        "answer": "HTTP 是明文传输，HTTPS 是 HTTP over TLS。TLS 主要解决三件事：加密传输防窃听，证书校验防中间人，完整性校验防篡改。面试里可以继续展开握手的大致过程：客户端和服务端协商协议和加密套件，服务端提供证书，双方协商会话密钥，之后用对称加密传输数据。",
        "follow_ups": ["证书的作用是什么？", "对称加密和非对称加密各自用在哪里？", "HTTPS 一定安全吗？"],
    },
    {
        "topic": "Linux 运维",
        "aliases": ("linux", "shell", "日志", "命令"),
        "question": "我看到你技能里写了 Linux 和 Shell。现在让你看一台服务器的内存、磁盘、进程和日志，你常用哪些命令？",
        "answer": "内存可以看 free -h、top 或 htop；磁盘看 df -h 和 du -sh；进程看 ps aux、top、pidstat；网络端口看 ss -tunlp；日志常用 tail -f、less、grep、journalctl。回答时要体现排障顺序：先看资源是否打满，再看进程和端口是否正常，最后结合应用日志定位具体错误。",
        "follow_ups": ["怎么持续查看日志新增内容？", "怎么查某个端口被哪个进程占用？", "CPU 很高你会怎么定位？"],
    },
    {
        "topic": "DDoS",
        "aliases": ("ddos", "拒绝服务"),
        "question": "素材里也提到 DDoS。你说说 DDoS 的基本原理，以及网络侧常见防护思路有哪些？",
        "answer": "DDoS 是用大量请求或流量耗尽目标带宽、连接数、计算资源或应用处理能力，让正常用户无法访问。防护思路包括流量清洗、限速、黑白名单、源认证、Anycast、高防线路、WAF/抗 D 设备联动，以及业务侧的缓存和降级。网络工程师回答时可以重点讲监控、识别异常流量、牵引清洗和保障核心业务可用。",
        "follow_ups": ["SYN Flood 的原理是什么？", "流量型和应用层 DDoS 有什么区别？", "你会看哪些指标判断被打了？"],
    },
    {
        "topic": "SQL 注入",
        "aliases": ("sql注入", "sql injection", "mysql"),
        "question": "你实训里接触过 Web 安全。SQL 注入的原理是什么，常见类型有哪些？",
        "answer": "SQL 注入的根因是后端把用户输入直接拼接进 SQL，导致攻击者可以改变原本查询逻辑。常见类型包括联合查询注入、报错注入、布尔盲注、时间盲注、堆叠注入和宽字节注入等。防御上优先使用参数化查询/预编译，配合输入校验、最小权限、错误信息收敛和 WAF 规则。",
        "follow_ups": ["如何判断一个登录框可能存在注入？", "布尔盲注和时间盲注有什么区别？", "为什么预编译能防注入？"],
    },
]


SECURITY_TOPIC_BANK = [
    {
        "topic": "SQL 注入",
        "aliases": ("sql注入", "sql injection", "mysql", "数据库注入"),
        "question": "我看你简历里写了 SQL 注入和 MySQL。你可以说说 SQL 注入的原理，以及常见的注入类型吗？",
        "answer": "SQL 注入的根因是后端把用户输入直接拼接进 SQL 语句，攻击者就可能改变原本的查询逻辑。常见类型包括联合查询注入、报错注入、布尔盲注、时间盲注、堆叠注入和宽字节注入。回答时还要补上防护：参数化查询或预编译、输入校验、数据库最小权限、错误信息收敛和日志审计。",
        "follow_ups": ["怎么判断一个参数可能存在注入？", "布尔盲注和时间盲注有什么区别？", "为什么预编译能防 SQL 注入？"],
    },
    {
        "topic": "XSS",
        "aliases": ("xss", "跨站脚本"),
        "question": "你接触过 XSS 吗？XSS 的常见类型有哪些，分别容易出现在哪些位置？",
        "answer": "XSS 是攻击者把恶意脚本注入页面并在其他用户浏览器执行的问题。常见分为反射型、存储型和 DOM 型：反射型常出现在搜索、报错和跳转参数里；存储型常在评论、个人资料、留言等可持久化内容里；DOM 型更多和前端脚本处理不当有关。防护上要根据输出上下文做编码，并配合 CSP、HttpOnly Cookie 和输入校验。",
        "follow_ups": ["存储型 XSS 为什么通常危害更大？", "HtmlEncode 和 JavaScript 编码有什么区别？", "HttpOnly 能解决所有 XSS 问题吗？"],
    },
    {
        "topic": "文件上传",
        "aliases": ("文件上传", "上传漏洞", "upload"),
        "question": "如果一个系统有文件上传功能，你会从哪些方向测试文件上传漏洞？",
        "answer": "先确认上传点的业务用途和鉴权，再看前后端是否只校验扩展名、MIME、文件头，是否存在双后缀、大小写绕过、解析差异、路径遍历或文件覆盖问题。还要关注上传后的访问路径、是否可执行、是否能被包含。防护应该是白名单校验、服务端重新命名、上传目录禁止脚本执行、文件与 Web 根目录隔离，并做好权限和审计。",
        "follow_ups": ["为什么只校验 Content-Type 不够？", "上传目录为什么不能允许脚本执行？", "如何验证上传功能不存在路径遍历？"],
    },
    {
        "topic": "Web 登录框测试",
        "aliases": ("登录", "认证", "验证码", "弱口令", "爆破"),
        "question": "如果给你一个 Web 登录界面，在授权测试前提下，你会按什么思路测试？",
        "answer": "我会先走一遍正常登录、找回密码和注册流程，梳理参数、Cookie、验证码和跳转逻辑；再检查弱口令、爆破限制、验证码绕过、SQL 注入、错误信息泄露、越权、会话固定、CSRF 和业务逻辑问题。最后从风险和修复角度汇总：身份认证要限速、加验证码和多因素校验，后端使用参数化查询，权限校验放在服务端。",
        "follow_ups": ["怎么判断系统有没有爆破防护？", "登录失败提示为什么不能太具体？", "越权测试重点看哪些接口？"],
    },
    {
        "topic": "WebShell 与应急响应",
        "aliases": ("应急响应", "挖矿", "webshell", "入侵", "告警"),
        "question": "如果客户反馈服务器可能被植入 WebShell 或被挖矿了，你会怎么做应急响应？",
        "answer": "先做隔离和止损，避免继续横向扩散，同时保留证据；然后从告警时间线入手，检查异常进程、网络连接、计划任务、启动项、Web 日志、系统日志和可疑账号。确认入口后清除恶意文件和持久化机制，修复漏洞、重置凭证、加固暴露面，最后复盘监控和告警规则。回答时要强调先隔离、再取证、后清理，不能一上来就删文件。",
        "follow_ups": ["Linux 下你会查哪些日志和命令？", "发现可疑进程怎么判断它是不是挖矿？", "为什么应急响应要先保留证据？"],
    },
    {
        "topic": "WAF/防火墙",
        "aliases": ("waf", "防火墙", "ips", "ids"),
        "question": "你能说说传统防火墙、WAF、IDS 和 IPS 分别解决什么问题吗？",
        "answer": "传统防火墙主要在网络边界根据 IP、端口和协议做访问控制；WAF 主要保护 Web 应用，关注 HTTP 请求中的 SQL 注入、XSS、文件上传等应用层攻击；IDS 偏检测和告警，通常旁路部署；IPS 偏在线阻断，需要更关注误报和性能。安服岗位回答要体现：设备只是防护体系的一环，还需要漏洞修复、日志审计和应急流程。",
        "follow_ups": ["WAF 一般部署在什么位置？", "为什么 IPS 容易涉及误阻断问题？", "WAF 能不能替代代码修复？"],
    },
    {
        "topic": "Linux 日志与排障",
        "aliases": ("linux", "shell", "日志", "journalctl", "grep"),
        "question": "我看你简历里写了 Linux 和 Shell。发现服务器异常时，你会如何快速查看进程、端口和日志？",
        "answer": "我会先看资源和异常进程，比如 top、ps aux、free -h、df -h；再看端口和外联，用 ss -tunlp 或 netstat；日志方面会看 journalctl、/var/log 下的认证、系统和 Web 服务日志，再用 grep、tail -f 结合时间线定位。安服场景里还要检查计划任务、启动项、可疑账号和最近修改文件。",
        "follow_ups": ["怎么查 80 端口被哪个进程占用？", "怎么持续查看日志新增内容？", "发现异常外联你下一步会做什么？"],
    },
    {
        "topic": "加密与 HTTPS",
        "aliases": ("https", "ssl", "tls", "加密", "对称加密", "非对称加密"),
        "question": "你说说对称加密和非对称加密的区别，以及 HTTPS 里它们分别怎么用？",
        "answer": "对称加密速度快，适合大量数据传输，但双方需要安全地共享密钥；非对称加密有公私钥，适合身份认证和密钥交换，但性能相对低。HTTPS 握手阶段用证书和非对称密码学完成身份校验、密钥协商，之后通常用对称加密传输业务数据，同时用完整性校验防篡改。",
        "follow_ups": ["数字证书主要解决什么问题？", "HTTPS 能防止所有攻击吗？", "TLS 握手中客户端如何验证服务端身份？"],
    },
]


SECURITY_PROJECT_QUESTION_BANK = [
    {
        "trigger": ("渗透", "靶场", "owasp", "漏洞"),
        "topic": "渗透测试流程",
        "question": "我看到你简历里有渗透或安全实训经历。你能按流程说一下，一次授权 Web 渗透测试通常怎么开展吗？",
        "answer": "我会先确认授权范围、测试时间和业务边界，再做资产梳理与信息收集；之后进行漏洞验证，包括认证、输入点、权限、文件上传、业务逻辑和组件风险；发现问题后要验证影响但控制风险，保留复现证据，最后输出风险等级、修复建议和复测结果。回答里要强调授权和最小影响，不能把扫描或利用说成无边界操作。",
        "follow_ups": ["信息收集通常包括哪些内容？", "漏洞风险等级怎么判断？", "发现高危问题后如何和客户沟通？"],
    },
    {
        "trigger": ("windows", "域控", "ad", "远程登录"),
        "topic": "Windows/域环境基础",
        "question": "你简历里提到 Windows 或域环境基础。域控在企业网络里主要负责什么，排查账号异常时你会关注哪些点？",
        "answer": "域控主要集中管理用户、计算机、认证和组策略。排查账号异常时，我会关注登录日志、异常时间和来源 IP、失败登录次数、权限组变更、新建账号、远程登录记录以及是否存在异常横向访问。安服岗位不一定要求把所有域渗透手法讲深，但要知道身份体系是企业安全的重要边界。",
        "follow_ups": ["域账号和本地账号有什么区别？", "远程登录暴露在公网有什么风险？", "如何降低暴力破解风险？"],
    },
    {
        "trigger": ("mysql", "php", "web", "网站"),
        "topic": "Web 项目安全",
        "question": "我看你有 Web 项目或 MySQL 相关经历。你会从哪些方面检查一个 Web 项目的常见安全问题？",
        "answer": "我会从输入、身份认证、权限控制、文件处理、错误处理、依赖组件和日志审计几个方向检查。具体包括 SQL 注入、XSS、文件上传、越权、弱口令、敏感信息泄露、目录遍历、反序列化以及过期组件。对每个发现都要说明触发条件、影响范围、复现证据和修复建议。",
        "follow_ups": ["水平越权和垂直越权分别是什么？", "为什么不能把详细异常直接返回给用户？", "怎么做依赖组件风险排查？"],
    },
]


PROJECT_QUESTION_BANK = [
    {
        "trigger": ("三层架构", "接入", "汇聚", "核心"),
        "topic": "园区网三层架构",
        "question": "我看你项目是企业园区网络，采用接入、汇聚、核心三层架构。你能说说这三层各自负责什么，为什么不直接一层交换机全接上吗？",
        "answer": "接入层负责终端接入、VLAN 划分和基础准入；汇聚层负责策略汇总、三层网关、路由汇聚和访问控制；核心层负责高速转发和网络骨干互联。三层架构的好处是边界清晰、扩展方便、故障影响范围更可控。面试时可以结合项目说：我把终端接入、跨 VLAN 通信、出口访问控制分别放在合适的位置，而不是把所有功能堆在一台设备上。",
        "follow_ups": ["如果核心层故障，业务会受到什么影响？", "网关放在接入层还是汇聚层有什么取舍？", "这个架构里 ACL 放在哪里更合理？"],
    },
    {
        "trigger": ("ensp", "华为", "vrp"),
        "topic": "eNSP/VRP 配置",
        "question": "你这个项目是在华为 eNSP 里做的。面试官如果让你现场讲配置思路，你会怎么从零把这个园区网配置起来？",
        "answer": "我会按顺序讲：先画拓扑和地址规划，再创建 VLAN、配置 Access/Trunk；然后配置三层网关和 OSPF，让各网段可达；接着做 MSTP、Eth-Trunk、VRRP 提升冗余和可靠性；最后配置 DHCP、WLAN、PPPoE/NAT/ACL，并用 ping、tracert、display 命令验证。重点不是背命令，而是说明每一步解决什么网络问题。",
        "follow_ups": ["你最常用哪些 display 命令？", "如果配置完 VLAN 间不通，你按什么顺序排查？", "eNSP 和真实设备相比有哪些差异？"],
    },
    {
        "trigger": ("mcp", "ai", "诊断", "topo"),
        "topic": "AI 网络诊断工具",
        "question": "你项目里写了 eNSP 网络故障 AI 诊断工具。这个工具具体解决什么痛点，MCP 在里面承担什么角色？",
        "answer": "这个项目的痛点是学习者或网络工程师排查 eNSP 拓扑时，需要手动看拓扑、配置和设备关系，效率低且容易漏。MCP 在这里可以作为 AI 和本地 eNSP 项目文件之间的标准工具接口，把 load_topo 这类能力封装出来，让 AI 读取拓扑和 VRP 配置，再辅助分析 VLAN、OSPF、STP 等问题。回答时要强调：AI 不是替代网络基础，而是把重复读取和初步归纳自动化。",
        "follow_ups": ["MCP 工具返回什么数据给 AI？", "这个工具怎么避免 AI 胡乱判断？", "如果诊断结果和真实设备状态不一致，你怎么验证？"],
    },
    {
        "trigger": ("nat", "acl", "internet", "pppoe"),
        "topic": "出口访问控制",
        "question": "项目里写了 PPPoE、NAT 和 ACL。你能把企业内网访问 Internet 的完整链路讲一遍吗？",
        "answer": "终端先通过 DHCP 获取地址、网关和 DNS，跨 VLAN 流量到达三层网关，再根据路由转发到出口设备。出口处通过 PPPoE 或静态公网链路接入运营商，然后用 NAT 把私网源地址转换成公网地址，同时 ACL 控制哪些网段、协议或端口允许出去。排障时可以按终端地址、网关、路由、NAT 命中、ACL 命中、DNS 解析逐层检查。",
        "follow_ups": ["能 ping 通公网 IP 但打不开网页可能是什么问题？", "ACL 和 NAT 的处理顺序会影响结果吗？", "如何验证 NAT 是否命中？"],
    },
]


BASELINE_QUESTIONS = [
    QuestionBlock(
        kind="基础运维/安全补充",
        topic="Web 登录框测试",
        question="素材里很多面试会问：如果给你一个 Web 登录界面，你会从哪些方向做安全测试？",
        answer="我会先做信息收集和正常登录流程确认，再测弱口令、验证码绕过、爆破限制、SQL 注入、XSS、CSRF、越权、逻辑漏洞和错误信息泄露。回答时要注意边界：这是授权测试场景，不能说成随便攻击真实系统。最后可以补充防护：参数化查询、验证码/限速、统一错误提示、权限校验和日志审计。",
        follow_ups=["如何判断有没有 SQL 注入点？", "登录失败提示为什么不能过细？", "你做过哪些靶场或实训验证？"],
    ),
    QuestionBlock(
        kind="基础运维/安全补充",
        topic="防火墙/WAF",
        question="你了解防火墙和 WAF 的区别吗？它们分别主要防什么？",
        answer="传统防火墙更多工作在三四层，关注 IP、端口、协议和访问控制；WAF 主要保护 Web 应用，关注 HTTP 请求里的 SQL 注入、XSS、文件上传等应用层攻击。面试中可以说：网络工程师需要理解边界设备怎么部署，安全方向还要知道不同设备解决的问题不同，不能把防火墙和 WAF 混为一谈。",
        follow_ups=["WAF 一般部署在哪里？", "IPS、IDS 和防火墙有什么区别？", "WAF 能不能替代代码层修复？"],
    ),
]


NETWORK_BASELINE_QUESTIONS = [
    QuestionBlock(
        kind="网络基础理论",
        topic="子网划分",
        question="给你一个地址段，比如 192.168.10.0/24，要划分给 4 个部门，你会怎么做子网规划？",
        answer="我会先确认每个部门需要多少主机数，再决定是否等长或 VLSM 划分。等长划分 4 个子网需要向主机位借 2 位，/24 会变成 /26，每个子网 64 个地址、可用 62 个。真实规划还要预留网关地址、网络设备地址和后续扩容空间。",
        follow_ups=["/26 的子网掩码是多少？", "网络地址、广播地址、可用地址怎么计算？", "为什么实际可用地址要减 2？"],
    ),
    QuestionBlock(
        kind="网络基础理论",
        topic="网络排障",
        question="如果用户说电脑连不上网，你作为网络工程师会按什么顺序排查？",
        answer="我会按从近到远、从底层到上层排查：先看网线/无线连接和网卡状态，再看 IP、掩码、网关、DNS 是否正确；然后 ping 网关、ping 同网段、ping 公网 IP、测试 DNS 解析；再检查交换机端口、VLAN、ACL、路由和出口 NAT。这样回答体现的是排障方法，而不是只背命令。",
        follow_ups=["能 ping 通 IP 但打不开域名是什么问题？", "只有某个 VLAN 不通你怎么查？", "怎么判断是终端问题还是网络设备问题？"],
    ),
    QuestionBlock(
        kind="网络基础理论",
        topic="路由选路",
        question="一台路由器同时学到多条去往同一目的网段的路由时，它通常依据什么原则选择最终路由？",
        answer="首先比较路由优先级或管理距离，优先选择来源更可信的路由协议；同一来源内再比较度量值，选择开销更小的路径。还要注意最长前缀匹配，目的地址会优先匹配掩码更长、更具体的路由。排障时我会结合路由表、协议邻居和下一跳状态一起判断。",
        follow_ups=["最长前缀匹配和路由协议优先级有什么区别？", "OSPF 的 Cost 通常和什么因素有关？", "路由表里有路由但报文仍不通，你还会看什么？"],
    ),
    QuestionBlock(
        kind="网络基础理论",
        topic="TCP 三次握手",
        question="你可以讲讲 TCP 三次握手每一步交换了什么信息，以及为什么不能只握手两次吗？",
        answer="客户端发送 SYN，服务端用 SYN+ACK 确认并提出自己的初始序列号，客户端再用 ACK 确认服务端的序列号，连接才建立。第三次握手让服务端确认客户端确实收到了自己的响应，避免历史连接请求造成资源误分配。",
        follow_ups=["TCP 四次挥手为什么通常需要四个报文？", "SYN Flood 利用了握手过程中的哪个特点？", "连接建立但应用仍不可用还要检查什么？"],
    ),
]


GENERAL_BASELINE_QUESTIONS = [
    QuestionBlock(
        kind="基础技术追问",
        topic="项目排障",
        question="我看你简历里写了项目经历。你挑一个技术问题，讲讲你是怎么发现、定位和解决的。",
        answer="我会先说明问题现象和影响范围，再讲我收集了哪些证据、如何缩小范围、采取了什么措施，最后说明结果和复盘。重点是让面试官听到完整的技术闭环。",
        follow_ups=["当时最容易误判的地方是什么？", "你怎么验证问题已经解决？", "如果再做一次会怎么改？"],
    ),
    QuestionBlock(
        kind="基础技术追问",
        topic="数据流与接口",
        question="你可以结合简历中的一个项目，讲讲一次请求从客户端到服务端再返回结果的大致过程吗？",
        answer="我会按入口、协议、路由、业务处理、数据访问和响应返回来讲，并指出每一层可能出现的错误。回答要结合项目里真实使用的接口、服务或数据库，避免只背抽象流程。",
        follow_ups=["你会在哪些位置记录日志？", "如何区分客户端、网络和服务端问题？", "接口异常时你先看哪些证据？"],
    ),
    QuestionBlock(
        kind="基础技术追问",
        topic="测试与验证",
        question="你简历里的项目或技术方案是怎么验证有效的？请讲一个具体的验证方法。",
        answer="我会先定义预期结果和验证指标，再准备可重复的测试场景，记录输入、环境和输出，最后和基线或需求逐项对比。这样既能证明功能完成，也能避免只凭主观感受判断方案有效。",
        follow_ups=["如何设计边界条件？", "测试失败时你怎么缩小问题范围？", "你会保留哪些验证记录？"],
    ),
    QuestionBlock(
        kind="基础技术追问",
        topic="技术原理与场景",
        question="从你简历列出的技术中挑一项，讲讲它解决的核心问题、适用场景和一个常见误区。",
        answer="我会先给出准确的定义，再说明它解决什么问题、为什么适合那个场景，最后结合简历中真实出现的技术或项目举例。对没有亲自负责的部分，我会明确说明了解范围，避免把听说过当成实际经验。",
        follow_ups=["这项技术和相近方案有什么区别？", "什么时候不适合使用它？", "你会通过什么实验验证理解正确？"],
    ),
]


SUPPLEMENTAL_TECHNICAL_PROMPTS = {
    "network_engineer": [
        ("IP 地址与网关", "终端的 IP 地址、子网掩码、默认网关和 DNS 分别起什么作用？", ["默认网关配置错误会有什么现象？", "同网段通信一定经过网关吗？", "DNS 配错会影响 ping 公网 IP 吗？"]),
        ("路由汇总", "为什么企业网络会做路由汇总？它对路由表规模和故障隔离有什么影响？", ["路由汇总可能带来什么黑洞风险？", "汇总地址如何计算？", "什么场景不适合过度汇总？"]),
        ("ACL 设计", "设计一条跨网段访问控制策略时，你会先梳理哪些业务信息，再写 ACL？", ["规则顺序为什么重要？", "如何验证不会误拦正常业务？", "ACL 应该放在靠近源还是目的的位置？"]),
        ("NAT 排障", "内网用户不能访问 Internet 时，你会如何从地址、路由、NAT 和 ACL 四个层面排查？", ["如何确认 NAT 规则是否命中？", "为什么有默认路由还可能不能上网？", "DNS 在排查中怎么验证？"]),
        ("DHCP Relay", "DHCP 服务器不在终端所在 VLAN 时，为什么需要 DHCP Relay，它转发了什么信息？", ["Relay 地址有什么作用？", "地址池和网关如何对应？", "客户端拿到地址但不能上网可能是什么原因？"]),
        ("IPv4 与 IPv6", "IPv4 地址紧缺时，NAT 和 IPv6 分别提供了什么思路？", ["IPv6 还需要 NAT 吗？", "双栈部署的常见风险是什么？", "IPv6 的邻居发现和 ARP 有什么关系？"]),
        ("QoS", "网络出现语音、视频和普通下载业务抢带宽时，QoS 的基本处理思路是什么？", ["分类和标记分别做什么？", "限速和整形有什么区别？", "如何验证 QoS 策略生效？"]),
        ("链路故障定位", "一条上联链路间歇性丢包，你会收集哪些证据来判断是物理层、二层还是三层问题？", ["接口错误计数代表什么？", "双工不匹配有什么表现？", "如何缩小故障发生范围？"]),
        ("网络监控", "你认为网络监控至少应覆盖哪些可用性、性能和容量指标？", ["什么指标适合告警？", "如何减少无效告警？", "链路利用率高是否一定代表故障？"]),
        ("配置变更", "生产网络变更前后，你会如何设计验证和回滚步骤？", ["为什么要准备回滚配置？", "如何评估变更影响范围？", "变更窗口内出现异常怎么办？"]),
        ("网络分层", "按照分层模型排障时，为什么通常从物理和链路层逐步往上查？", ["什么情况下应先看应用日志？", "ping 能说明哪些问题，不能说明哪些问题？", "如何避免同时改多个变量？"]),
        ("安全边界", "网络分区和最小访问权限为什么是企业网络安全设计的重要原则？", ["办公网和服务器网为什么要分区？", "东西向流量如何控制？", "如何验证分区策略有效？"]),
    ],
    "security_service": [
        ("信息收集边界", "一次授权安全测试开始前，为什么要明确资产范围、测试时间和禁止操作？", ["未授权扫描有什么风险？", "资产清单通常包含什么？", "发现超出范围的高危问题怎么办？"]),
        ("输入校验", "输入校验和输出编码分别防什么问题，为什么不能只依赖前端校验？", ["白名单和黑名单有什么区别？", "不同输出上下文为什么要不同编码？", "服务端校验如何和业务规则结合？"]),
        ("会话安全", "一个 Web 应用的 Session 或 Token 设计中，哪些问题可能导致会话被盗用？", ["Cookie 的 Secure 和 HttpOnly 分别有什么作用？", "登录后为什么要更新会话标识？", "Token 过期如何平衡安全和体验？"]),
        ("CSRF", "CSRF 的攻击条件是什么，常见防护措施为什么有效？", ["SameSite Cookie 有什么作用？", "CSRF Token 如何验证？", "哪些接口更需要重点防护？"]),
        ("敏感信息泄露", "测试或巡检时，哪些位置容易泄露账号、密钥、配置或个人信息？", ["错误回显为什么有风险？", "日志中如何处理敏感字段？", "发现泄露后第一步应该做什么？"]),
        ("最小权限", "数据库、系统账号和应用服务为什么都要遵循最小权限原则？", ["权限过大有哪些实际后果？", "如何审计权限是否合理？", "临时权限到期后怎么处理？"]),
        ("补丁与漏洞管理", "发现一个高危组件漏洞后，如何安排验证、缓解、修复和复测？", ["不能立即升级时有哪些临时缓解措施？", "怎么确认资产是否受影响？", "复测应验证哪些内容？"]),
        ("WAF 规则", "WAF 规则命中率和误报率如何权衡，为什么 WAF 不能替代代码修复？", ["什么情况需要先观察再阻断？", "规则变更如何回滚？", "绕过 WAF 是否代表漏洞不存在？"]),
        ("恶意文件排查", "发现可疑文件时，为什么不能直接删除？你会先记录哪些证据？", ["文件哈希有什么作用？", "如何判断是否存在持久化？", "隔离主机前后要注意什么？"]),
        ("横向移动风险", "企业内网中，弱口令、共享账号和过度信任为什么会放大横向移动风险？", ["如何降低远程管理暴露面？", "分段网络有什么帮助？", "异常登录如何发现？"]),
        ("应急沟通", "安全事件处理中，技术处置和客户/业务沟通应如何并行开展？", ["哪些事实可以对外确认？", "为什么要记录时间线？", "什么时候需要升级响应级别？"]),
        ("安全报告", "一份可交付的漏洞报告除了复现步骤，还应该让修复方得到哪些信息？", ["风险等级如何解释？", "修复建议如何写得可执行？", "复测结论要包含什么？"]),
        ("日志留存", "为什么日志留存时间、时间同步和字段完整性会直接影响溯源质量？", ["NTP 时间漂移有什么后果？", "哪些日志应优先集中收集？", "日志访问权限怎么控制？"]),
    ],
    "general": [
        ("需求澄清", "接到一个技术需求时，你会怎样把模糊描述拆成可验证的目标？", ["如何识别隐含约束？", "验收标准怎样定义？", "需求变化如何记录？"]),
        ("故障复现", "遇到线上或测试问题时，为什么要先尝试稳定复现？", ["复现不了怎么办？", "最小复现环境有什么价值？", "如何记录复现条件？"]),
        ("日志与监控", "定位技术问题时，日志、指标和链路追踪分别提供什么证据？", ["没有日志时怎么办？", "如何设计有价值的日志字段？", "告警阈值如何设置？"]),
        ("缓存一致性", "引入缓存通常解决什么问题，又会带来哪些一致性风险？", ["缓存失效策略有哪些？", "如何避免缓存穿透？", "什么场景不适合缓存？"]),
        ("数据库索引", "数据库查询变慢时，为什么不能只盲目加索引？", ["如何看执行计划？", "索引为什么会影响写入？", "联合索引顺序如何考虑？"]),
        ("并发控制", "多个请求同时修改同一份数据时，常见的一致性问题有哪些？", ["乐观锁和悲观锁有什么区别？", "幂等性为什么重要？", "如何避免重复提交？"]),
        ("异常处理", "一个可靠的服务应如何区分可恢复异常和不可恢复异常？", ["错误信息为什么不能全部返回给用户？", "重试什么时候会适得其反？", "如何设计降级？"]),
        ("代码可维护性", "你会用哪些标准判断一段实现是否易维护，而不只是能运行？", ["重复代码如何处理？", "何时需要拆分模块？", "如何给复杂逻辑补测试？"]),
        ("发布策略", "一次功能上线前，你会如何安排测试、灰度、监控和回滚？", ["灰度指标怎么选择？", "发现异常如何止损？", "回滚前要检查什么？"]),
        ("性能优化", "开始性能优化前，为什么要先测量和定位，而不是凭感觉改代码？", ["常见性能瓶颈有哪些？", "如何建立性能基线？", "优化后怎么防止回退？"]),
        ("安全基础", "技术项目中，输入、权限、依赖和日志为什么都是基础安全检查点？", ["如何避免把密钥写进代码？", "依赖升级需要注意什么？", "权限校验放在哪一层？"]),
        ("技术选型", "技术选型时，功能、团队能力、成本和长期维护之间应该如何权衡？", ["如何验证选型假设？", "为什么不能只看流行度？", "遇到技术债如何处理？"]),
    ],
}


PROFILE_KEYWORDS = {
    "network_engineer": (
        "vlan", "ospf", "vrrp", "mstp", "stp", "ensp", "vrp", "交换机", "路由器",
        "网络工程师", "园区网络", "dhcp", "pppoe", "eth-trunk", "wlan", "capwap",
    ),
    "security_service": (
        "安服", "渗透", "漏洞", "sql注入", "xss", "csrf", "文件上传", "应急响应",
        "webshell", "waf", "ids", "ips", "靶场", "owasp", "安全服务", "代码审计",
        "网络安全", "域控", "挖矿", "攻防",
    ),
}

PROFILE_LABELS = {
    "network_engineer": "网络工程师",
    "security_service": "安服与渗透",
    "general": "通用技术",
}


@dataclass
class ResumeSnapshot:
    source_name: str
    text: str
    lines: list[str]
    sections: dict[str, list[str]] = field(default_factory=dict)
    keywords: list[str] = field(default_factory=list)
    metrics: list[str] = field(default_factory=list)
    title: str | None = None
    profile: str = "general"


def load_resume_text(source: str | Path) -> tuple[str, str]:
    path = Path(source)
    if not path.exists():
        raise FileNotFoundError(f"Resume source not found: {path}")

    suffix = path.suffix.lower()
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="ignore"), path.name
    if suffix == ".pdf":
        return _read_pdf(path), path.name
    if suffix == ".docx":
        return _read_docx(path), path.name
    if suffix == ".doc":
        raise RuntimeError("Legacy .doc files are not supported directly; convert the resume to .docx or .pdf first.")
    return path.read_text(encoding="utf-8", errors="ignore"), path.name


def _read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except Exception as exc:  # pragma: no cover - dependency error
        raise RuntimeError("PDF support requires the pypdf package.") from exc

    reader = PdfReader(str(path))
    pages: list[str] = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return "\n".join(pages)


def _read_docx(path: Path) -> str:
    try:
        from docx import Document
    except Exception as exc:  # pragma: no cover - dependency error
        raise RuntimeError("DOCX support requires python-docx.") from exc

    document = Document(str(path))
    chunks: list[str] = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            chunks.append(text)
    return "\n".join(chunks)


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = []
    for line in text.split("\n"):
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def parse_resume(text: str, source_name: str = "resume") -> ResumeSnapshot:
    clean = normalize_text(text)
    lines = clean.split("\n")
    sections = _extract_sections(lines)
    keywords = _extract_keywords(clean)
    metrics = _extract_metrics(clean)
    title = _guess_title(lines)
    profile = _detect_profile(clean, sections)
    return ResumeSnapshot(
        source_name=source_name,
        text=clean,
        lines=lines,
        sections=sections,
        keywords=keywords,
        metrics=metrics,
        title=title,
        profile=profile,
    )


def _detect_profile(text: str, sections: dict[str, list[str]] | None = None) -> str:
    normalized = text.lower()
    focus_text = normalized
    if sections:
        focused_lines: list[str] = []
        for section in ("skills", "project_experience", "work_experience", "internship"):
            focused_lines.extend(sections.get(section, []))
        if focused_lines:
            focus_text = "\n".join(focused_lines).lower()

    scores = {
        profile: sum(
            focus_text.count(keyword.lower()) * 3 + normalized.count(keyword.lower())
            for keyword in keywords
        )
        for profile, keywords in PROFILE_KEYWORDS.items()
    }
    if scores["network_engineer"] >= scores["security_service"] + 6 and scores["network_engineer"] > 0:
        return "network_engineer"
    best_profile = max(scores, key=scores.get)
    if scores[best_profile] == 0:
        return "general"
    return best_profile


def _guess_title(lines: list[str]) -> str | None:
    for line in lines[:8]:
        cleaned = line.strip(" ：:")
        if cleaned in GENERIC_TITLE_LINES:
            continue
        if 2 <= len(cleaned) <= 40 and not re.search(r"[\d@:/]", cleaned):
            if any(ch.isalpha() for ch in cleaned) or any("\u4e00" <= ch <= "\u9fff" for ch in cleaned):
                return cleaned
    return None


def _extract_sections(lines: list[str]) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {name: [] for name in SECTION_ORDER}
    sections["preamble"] = []
    current = "preamble"

    for line in lines:
        heading = _match_heading(line)
        if heading:
            current = heading
            continue
        target = current if current in sections else "preamble"
        sections[target].append(line)

    for name in list(sections):
        sections[name] = _dedupe_lines(sections[name])
    return sections


def _match_heading(line: str) -> str | None:
    normalized = line.lower().strip(" ：:.-")
    for canonical, aliases in SECTION_ALIASES.items():
        for alias in aliases:
            if normalized == alias.lower():
                return canonical
            if normalized.startswith(alias.lower() + " ") or normalized.startswith(alias.lower() + "："):
                return canonical
    if len(normalized) <= 12 and any(alias.lower() in normalized for aliases in SECTION_ALIASES.values() for alias in aliases):
        for canonical, aliases in SECTION_ALIASES.items():
            if any(alias.lower() in normalized for alias in aliases):
                return canonical
    return None


def _dedupe_lines(lines: Iterable[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for line in lines:
        item = line.strip()
        if not item or item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result


def _extract_keywords(text: str, limit: int = 12) -> list[str]:
    tokens = re.findall(r"[\u4e00-\u9fff]{2,}|[A-Za-z][A-Za-z0-9_+\-]{1,}", text)
    counter = Counter()
    for token in tokens:
        cleaned = token.strip().strip("，。；：,.!！")
        lowered = cleaned.lower()
        if len(cleaned) < 2 or lowered in STOPWORDS or cleaned in STOPWORDS:
            continue
        if cleaned.isdigit():
            continue
        counter[cleaned] += 1
    ordered = [token for token, _ in counter.most_common(limit)]
    return ordered


def _extract_metrics(text: str, limit: int = 8) -> list[str]:
    patterns = [
        r"\d+(?:\.\d+)?%",
        r"\d+(?:\.\d+)?\s?(?:k|K|万|w|W|人|天|月|周|小时|倍|元|次|条|分|秒)",
        r"\d{4}\s*[-~]\s*\d{4}",
    ]
    hits: list[str] = []
    for pattern in patterns:
        hits.extend(re.findall(pattern, text))
    deduped: list[str] = []
    seen: set[str] = set()
    for hit in hits:
        normalized = hit.replace(" ", "")
        if normalized in seen:
            continue
        seen.add(normalized)
        deduped.append(normalized)
    return deduped[:limit]


def _clean_snippets(lines: list[str], limit: int = 3) -> list[str]:
    snippets: list[str] = []
    for line in lines:
        text = line.strip().lstrip("-*•0123456789.、) ")
        text = re.sub(r"\s+", " ", text)
        if text and text not in snippets:
            snippets.append(text)
        if len(snippets) >= limit:
            break
    return snippets


def _section_label(section: str) -> str:
    labels = {
        "work_experience": "工作经历",
        "project_experience": "项目经历",
        "skills": "技能",
        "education": "教育背景",
        "awards": "荣誉/奖励",
        "summary": "自我评价",
        "internship": "实习经历",
        "other": "其他经历",
    }
    return labels.get(section, section)


def _pick_keyword(keywords: list[str], fallback: str) -> str:
    return keywords[0] if keywords else fallback


def _join_short(items: list[str], fallback: str) -> str:
    filtered = [item for item in items if item]
    return "，".join(filtered[:2]) if filtered else fallback


def _find_resume_context(
    snapshot: ResumeSnapshot,
    aliases: Iterable[str],
    preferred_sections: Iterable[str],
) -> tuple[str, str] | None:
    candidates: list[tuple[str, str]] = []
    for section in preferred_sections:
        candidates.extend((line, section) for line in snapshot.sections.get(section, []))
    candidates.extend((line, "resume") for line in snapshot.lines)
    lowered_aliases = [alias.lower() for alias in aliases]
    seen: set[str] = set()
    for line, section in candidates:
        cleaned = re.sub(r"\s+", " ", line.strip(" -*•"))
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        if any(alias in cleaned.lower() for alias in lowered_aliases):
            return cleaned[:180], section
    return None


def _question_tail(question: str) -> str:
    markers = ("你可以", "你能", "你说说", "你能说说", "如果给你")
    tail = question
    for marker in markers:
        index = question.find(marker)
        if index >= 0:
            tail = question[index + len(marker):]
            break
    tail = tail.lstrip("，, ：: ")
    tail = re.sub(r"^(和我|跟我|给我|向我)?\s*(说说|讲讲|说一下|介绍一下)\s*", "", tail)
    return tail or question


def _personalize_skill_question(question: str, context: str, source_section: str) -> str:
    tail = _question_tail(question)
    source_label = {
        "skills": "专业技能",
        "project_experience": "项目经历",
        "work_experience": "工作经历",
        "internship": "实习经历",
        "resume": "简历",
    }.get(source_section, "简历")
    return f"我看你简历的{source_label}里写着“{context}”。你可以结合这项内容，讲讲{tail}"


def _personalize_project_question(topic: str, context: str) -> str:
    return (
        f"我看到你项目经历里写着“{context}”。结合这个项目，你能讲讲{topic}相关的原理或设计思路、你具体负责的部分，以及你怎么验证结果吗？"
    )


def _topic_blocks(snapshot: ResumeSnapshot) -> list[QuestionBlock]:
    text = snapshot.text.lower()
    blocks: list[QuestionBlock] = []
    bank = {
        "network_engineer": TOPIC_BANK,
        "security_service": SECURITY_TOPIC_BANK,
        "general": [*TOPIC_BANK, *SECURITY_TOPIC_BANK],
    }.get(snapshot.profile, TOPIC_BANK)
    for item in bank:
        aliases = item["aliases"]
        if any(alias.lower() in text for alias in aliases):
            evidence = _find_resume_context(
                snapshot,
                aliases,
                ("skills", "project_experience", "work_experience", "internship"),
            )
            context = evidence[0] if evidence else None
            blocks.append(
                QuestionBlock(
                    kind="理论知识高频追问",
                    topic=item["topic"],
                    question=_personalize_skill_question(item["question"], context, evidence[1]) if evidence else item["question"],
                    answer=item["answer"],
                    follow_ups=list(item["follow_ups"]),
                    context=context,
                )
            )
    return blocks


def _project_blocks(snapshot: ResumeSnapshot) -> list[QuestionBlock]:
    project_text = "\n".join(snapshot.sections.get("project_experience", []))
    search_text = (project_text or snapshot.text).lower()
    blocks: list[QuestionBlock] = []
    bank = (
        SECURITY_PROJECT_QUESTION_BANK
        if snapshot.profile == "security_service"
        else PROJECT_QUESTION_BANK
    )
    for item in bank:
        if any(trigger.lower() in search_text for trigger in item["trigger"]):
            evidence = _find_resume_context(
                snapshot,
                item["trigger"],
                ("project_experience", "work_experience", "internship"),
            )
            context = evidence[0] if evidence else None
            blocks.append(
                QuestionBlock(
                    kind="项目经历深挖",
                    topic=item["topic"],
                    question=_personalize_project_question(item["topic"], context) if context else item["question"],
                    answer=item["answer"],
                    follow_ups=list(item["follow_ups"]),
                    context=context,
                )
            )
    return blocks


def _fallback_technical_blocks(profile: str = "network_engineer") -> list[QuestionBlock]:
    if profile == "security_service":
        return [
            QuestionBlock(
                kind="理论知识高频追问",
                topic="漏洞验证与风险判断",
                question="发现一个疑似高危漏洞时，你会怎么确认它是否真实存在，以及怎么判断影响范围？",
                answer="我会先确认测试授权和影响边界，再用低风险方式验证触发条件，记录请求、响应和环境信息，避免直接破坏数据。确认后从可利用性、影响资产、权限范围、数据敏感度和业务暴露面判断风险等级，最后给出修复建议和复测标准。",
                follow_ups=["如何避免验证漏洞时影响生产业务？", "漏洞报告至少应该包含哪些内容？", "修复后怎么做复测？"],
            ),
            QuestionBlock(
                kind="理论知识高频追问",
                topic="安全运营",
                question="安服工作中每天可能会接触大量告警，你会怎么判断告警优先级？",
                answer="我会结合资产重要性、告警可信度、攻击阶段、是否已经造成影响、攻击源和受影响范围判断优先级。高价值资产、明确入侵迹象、持续外联或权限提升类告警要优先处置，同时保留时间线和证据，避免只看告警名称下结论。",
                follow_ups=["误报和漏报怎么平衡？", "什么情况需要升级为应急事件？", "如何形成可交付的日报或周报？"],
            ),
            QuestionBlock(
                kind="理论知识高频追问",
                topic="身份认证与授权",
                question="认证和授权分别解决什么问题？在 Web 或企业安全场景里，你会重点检查哪些风险？",
                answer="认证回答‘你是谁’，授权回答‘你能做什么’。安全检查要关注弱口令、会话管理、权限边界、水平越权、垂直越权、默认权限和服务端是否真正校验权限，不能只依赖前端隐藏按钮。",
                follow_ups=["水平越权和垂直越权有什么区别？", "为什么权限校验必须放在服务端？", "会话失效通常要检查哪些点？"],
            ),
            QuestionBlock(
                kind="理论知识高频追问",
                topic="安全日志分析",
                question="分析一台服务器是否存在入侵迹象时，你会如何把系统日志、Web 日志和网络连接串成一条时间线？",
                answer="我会先统一时间范围，再对照登录记录、Web 请求、异常进程、外联地址、文件修改和计划任务，寻找同一时间段内的因果关系。结论要区分已确认事实、可疑线索和待验证假设，并保留原始证据。",
                follow_ups=["时间线中的时间不一致怎么办？", "哪些日志最容易被攻击者清理？", "如何降低取证过程对现场的影响？"],
            ),
            QuestionBlock(
                kind="理论知识高频追问",
                topic="漏洞风险判断",
                question="一个漏洞是否一定是高危，通常要结合哪些因素判断？",
                answer="我会结合可利用性、是否需要认证、受影响资产的重要性、数据敏感度、权限范围、是否能横向扩散以及对机密性、完整性、可用性的影响判断，而不是只看漏洞名称或扫描器分数。",
                follow_ups=["为什么同一个漏洞在不同资产上风险不同？", "如何区分误报和真实漏洞？", "报告中如何写清修复优先级？"],
            ),
        ]
    if profile == "general":
        return [
            QuestionBlock(
                kind="理论知识高频追问",
                topic="技术排障",
                question="遇到一个你没有见过的技术问题时，你通常会怎么定位？",
                answer="我会先复现和界定问题范围，再收集日志、配置、版本和环境差异，建立最小验证场景，逐步排除变量。确认根因后再修复，并补上验证和回滚方式。",
                follow_ups=["如何避免凭经验盲目修改？", "你会如何记录排障过程？", "什么时候会寻求他人帮助？"],
            ),
            QuestionBlock(
                kind="理论知识高频追问",
                topic="数据结构与复杂度",
                question="你可以结合简历中的一个技术实现，讲讲你为什么选择某种数据结构，以及它对时间复杂度有什么影响吗？",
                answer="我会先说明操作需求，再比较数组、链表、哈希表、树等结构在查找、插入和删除上的复杂度，最后结合项目说明为什么这个选择能满足性能和可维护性要求。",
                follow_ups=["最坏情况下复杂度是多少？", "如何验证性能瓶颈确实在这里？", "空间复杂度需要怎么权衡？"],
            ),
            QuestionBlock(
                kind="理论知识高频追问",
                topic="接口可靠性",
                question="如果一个接口偶发超时，你会从哪些层面判断是网络、服务处理还是下游依赖造成的？",
                answer="我会先看请求链路和时间戳，再对比客户端、网关、应用日志、数据库或外部服务的耗时，结合监控和复现结果拆分总耗时。确认根因后再决定优化、超时控制、重试或降级策略。",
                follow_ups=["重试为什么可能放大故障？", "如何设置合理的超时时间？", "你会补哪些监控指标？"],
            ),
            QuestionBlock(
                kind="理论知识高频追问",
                topic="版本与依赖管理",
                question="项目依赖或运行环境升级时，你会如何评估兼容性和回滚风险？",
                answer="我会先确认版本差异和变更内容，再在隔离环境跑测试和关键链路验证，记录配置、数据库和依赖变更，准备回滚方案后再分阶段发布。",
                follow_ups=["哪些变更需要重点做回归？", "如何验证回滚真的可用？", "线上出现兼容问题时先保业务还是先定位？"],
            ),
        ]
    return [
        QuestionBlock(
            kind="理论知识高频追问",
            topic="子网划分",
            question="给你一个地址段，比如 192.168.10.0/24，要划分给 4 个部门，你会怎么做子网规划？",
            answer="我会先确认每个部门需要多少主机数，再决定是否等长或 VLSM 划分。等长划分 4 个子网需要向主机位借 2 位，/24 会变成 /26，每个子网 64 个地址、可用 62 个。真实规划还要预留网关地址、网络设备地址和后续扩容空间。",
            follow_ups=["/26 的子网掩码是多少？", "网络地址、广播地址、可用地址怎么计算？", "为什么实际可用地址要减 2？"],
        ),
        QuestionBlock(
            kind="理论知识高频追问",
            topic="网络排障",
            question="如果用户说电脑连不上网，你作为网络工程师会按什么顺序排查？",
            answer="我会按从近到远、从底层到上层排查：先看网线/无线连接和网卡状态，再看 IP、掩码、网关、DNS 是否正确；然后 ping 网关、ping 同网段、ping 公网 IP、测试 DNS 解析；再检查交换机端口、VLAN、ACL、路由和出口 NAT。这样回答体现的是排障方法，而不是只背命令。",
            follow_ups=["能 ping 通 IP 但打不开域名是什么问题？", "只有某个 VLAN 不通你怎么查？", "怎么判断是终端问题还是网络设备问题？"],
        ),
        QuestionBlock(
            kind="理论知识高频追问",
            topic="ARP",
            question="你说说 ARP 的作用和基本过程，以及 ARP 欺骗为什么会影响局域网通信？",
            answer="ARP 用来把同一二层网络中的 IPv4 地址解析成 MAC 地址。主机先广播请求，目标主机单播回复，结果通常会缓存。攻击者伪造 ARP 应答就可能污染缓存，把流量引向自己，造成中间人或通信中断。",
            follow_ups=["ARP 表异常时你会看哪些命令？", "跨网段通信还需要终端解析目标主机的 MAC 吗？", "常见的 ARP 防护思路有哪些？"],
        ),
        QuestionBlock(
            kind="理论知识高频追问",
            topic="DNS",
            question="DNS 从域名解析到 IP 大致经历哪些步骤？如果能 ping 通公网 IP 但域名打不开，你怎么判断问题在哪？",
            answer="客户端通常先查本地缓存，再向配置的递归 DNS 查询，递归服务器按根、顶级域和权威 DNS 逐级获取结果并返回。能 ping 通 IP 说明基础连通性可能正常，接下来要检查 DNS 配置、解析响应、缓存、端口 53 和浏览器代理等。",
            follow_ups=["递归查询和迭代查询有什么区别？", "DNS 常用 UDP 还是 TCP？", "如何用命令验证 DNS 解析链路？"],
        ),
        QuestionBlock(
            kind="理论知识高频追问",
            topic="交换机转发",
            question="交换机是如何学习 MAC 地址并决定从哪个端口转发数据帧的？",
            answer="交换机收到帧时会先把源 MAC 和入端口写入 MAC 地址表，再根据目的 MAC 查表转发；查不到时通常在同 VLAN 内泛洪，广播帧也会泛洪。MAC 表老化、环路或 VLAN 配置错误都会导致异常转发。",
            follow_ups=["未知单播和广播有什么区别？", "MAC 地址表震荡通常说明什么？", "Trunk 链路上为什么要携带 VLAN 标识？"],
        ),
        QuestionBlock(
            kind="理论知识高频追问",
            topic="网络高可用",
            question="网络设计里为什么要做链路或网关冗余？MSTP、Eth-Trunk 和 VRRP 分别解决什么问题？",
            answer="冗余是为了避免单条链路或单台网关故障导致业务中断。MSTP 主要防止二层环路并控制 VLAN 的转发路径，Eth-Trunk 聚合多条物理链路提供带宽和链路冗余，VRRP 为终端提供可切换的虚拟网关。",
            follow_ups=["冗余做得越多越好吗？", "主备切换时如何验证业务连续性？", "如何避免环路和冗余配置互相影响？"],
        ),
    ]


def _dedupe_blocks(blocks: Iterable[QuestionBlock]) -> list[QuestionBlock]:
    result: list[QuestionBlock] = []
    seen: set[str] = set()
    for block in blocks:
        key = block.question
        if key in seen:
            continue
        seen.add(key)
        result.append(block)
    return result


def _follow_up_answer(question: str) -> str:
    """Return a brief reference answer for a follow-up question."""
    answer = FOLLOW_UP_ANSWERS.get(question.strip())
    if answer:
        return answer
    return (
        "回答时先给出结论，再补充关键原理或排查步骤，"
        "最后结合简历里的具体场景举例说明。"
    )


def _section_summary(snapshot: ResumeSnapshot) -> list[str]:
    lines: list[str] = []
    for section in ("project_experience", "skills", "internship", "education"):
        label = _section_label(section)
        snippets = _clean_snippets(snapshot.sections.get(section, []), limit=2)
        if snippets:
            lines.append(f"- {label}：{snippets[0]}")
    return lines


def _resume_driven_blocks(snapshot: ResumeSnapshot) -> list[QuestionBlock]:
    blocks: list[QuestionBlock] = []
    for section in ("project_experience", "skills", "work_experience", "internship"):
        snippets = _clean_snippets(snapshot.sections.get(section, []), limit=1)
        if not snippets:
            continue
        evidence = snippets[0]
        if section == "skills":
            question = (
                f"我看你专业技能里写着“{evidence}”。你可以选其中一项，讲讲它的核心原理、适用场景，"
                "以及你在项目里是怎么使用或验证的吗？"
            )
        elif section == "project_experience":
            question = (
                f"我看到你项目经历里写着“{evidence}”。结合这个项目，你能讲讲其中一个关键技术的原理、"
                "设计取舍、你具体负责的部分，以及你怎么验证结果吗？"
            )
        else:
            label = _section_label(section)
            question = (
                f"我看到你{label}里写着“{evidence}”。这段经历涉及的核心技术或安全原理是什么，"
                "你当时具体做了哪一步，又是怎么确认结果的？"
            )
        _, answer, follow_ups = _compose_question(
            section,
            snippets,
            snapshot.keywords,
            snapshot.metrics,
            len(blocks),
        )
        blocks.append(
            QuestionBlock(
                kind="简历项目/技能深挖",
                topic=f"{_section_label(section)}深挖",
                question=question,
                answer=answer,
                follow_ups=list(follow_ups),
                context=evidence,
            )
        )
    return blocks


def _supplemental_technical_blocks(profile: str) -> list[QuestionBlock]:
    blocks: list[QuestionBlock] = []
    for topic, question, follow_ups in SUPPLEMENTAL_TECHNICAL_PROMPTS.get(profile, []):
        blocks.append(
            QuestionBlock(
                kind="理论知识补充",
                topic=topic,
                question=question,
                answer=(
                    "回答时先给出准确的定义和核心原理，再说明它解决的问题、适用场景和排查或验证方式。"
                    "最后要结合简历中真实出现的技能或项目补充案例；没有亲自负责的内容要说明了解范围。"
                ),
                follow_ups=list(follow_ups),
            )
        )
    return blocks


def _compose_question(section: str, snippets: list[str], keywords: list[str], metrics: list[str], idx: int) -> tuple[str, str, list[str]]:
    label = _section_label(section)
    primary = snippets[0] if snippets else _pick_keyword(keywords, label)
    secondary = snippets[1] if len(snippets) > 1 else _pick_keyword(keywords[1:], "细节")
    metric = metrics[0] if metrics else "量化结果"

    if section == "work_experience":
        question = f"你在{label}里最能代表你能力的那段经历是什么？请讲讲背景、你的职责和结果。"
        answer = (
            f"我会重点讲 {primary} 这段经历。"
            f"当时我负责 {secondary}，目标是把这件事真正落地。"
            f"我的做法是先把问题拆开，再推动执行，最后用 {metric} 或类似结果去验证价值。"
        )
    elif section == "project_experience":
        question = f"简历里的{label}里，哪一个项目最值得深挖？你在里面具体做了什么？"
        answer = (
            f"我会选 {primary}。"
            f"我主要负责 {secondary}，过程中优先处理最影响结果的环节。"
            f"最后我会用 {metric}、交付质量或业务结果来证明这段经历的价值。"
        )
    elif section == "skills":
        question = f"你简历里写到的这些{label}，哪些是你真正用在项目里的？"
        answer = (
            f"我会结合 {primary} 和 {secondary} 来回答。"
            f"这些能力不是只停留在会用，而是已经在实际项目中支持过需求实现、排查问题或效率提升。"
            f"如果继续追问，我也可以补充具体场景和细节。"
        )
    elif section == "education":
        question = f"你的{label}和现在目标岗位之间，有什么直接关联？"
        answer = (
            f"我会从 {primary} 这部分切入。"
            f"它帮我建立了基础方法和学习能力，也让我更容易把后续项目里的知识串起来。"
            f"如果面试官追问，我会补充自己如何把课堂或学习内容迁移到实际任务里。"
        )
    elif section == "awards":
        question = f"你在{label}里提到的成果，具体是怎么做出来的？"
        answer = (
            f"我会先说明 {primary} 的背景，再讲我做了什么。"
            f"关键不是只说结果，而是把过程中自己的决策、协作和复盘说清楚。"
            f"这样面试官才能判断这项成果是不是可以迁移到新岗位。"
        )
    elif section == "summary":
        question = f"你这段{label}里最想让面试官记住的一点是什么？"
        answer = (
            f"我会把 {primary} 作为主线，再补充 {secondary} 作为支撑。"
            f"表达时尽量落到具体经历和结果，而不是只给抽象判断。"
        )
    elif section == "internship":
        question = f"你的{label}对后续正式工作能力的帮助主要体现在哪？"
        answer = (
            f"我会用 {primary} 这段经历来说明。"
            f"它让我更早接触真实协作、交付节奏和问题处理方式。"
        )
    else:
        question = f"关于{label}这部分，你最想补充哪一个细节？"
        answer = (
            f"我会围绕 {primary} 来展开，补充具体动作、结果和复盘。"
            f"如果只有一句话，我会强调这部分经历对目标岗位的相关性。"
        )

    follow_ups = GENERIC_FOLLOW_UPS.get(section, GENERIC_FOLLOW_UPS["default"])
    return question, answer, follow_ups


def build_report(snapshot: ResumeSnapshot, question_count: int = 18, title: str | None = None) -> str:
    question_count = max(1, min(int(question_count), 20))
    sections = [section for section in SECTION_ORDER if snapshot.sections.get(section)]
    if not sections:
        sections = ["default"]

    if snapshot.profile == "network_engineer":
        base_blocks = NETWORK_BASELINE_QUESTIONS
    elif snapshot.profile == "security_service":
        base_blocks = BASELINE_QUESTIONS
    else:
        base_blocks = GENERAL_BASELINE_QUESTIONS
    blocks = _dedupe_blocks(
        [
            *_topic_blocks(snapshot),
            *_project_blocks(snapshot),
            *_resume_driven_blocks(snapshot),
            *base_blocks,
            *_fallback_technical_blocks(snapshot.profile),
            *_supplemental_technical_blocks(snapshot.profile),
        ]
    )
    fallback_blocks = [
        *base_blocks,
        *_fallback_technical_blocks(snapshot.profile),
        *_supplemental_technical_blocks(snapshot.profile),
    ]
    fallback_index = 0
    while len(blocks) < question_count and fallback_index < len(fallback_blocks):
        template = fallback_blocks[fallback_index]
        if all(existing.question != template.question for existing in blocks):
            blocks.append(template)
        fallback_index += 1
    blocks = blocks[:question_count]

    source_stem = Path(snapshot.source_name).stem
    owner = _nice_owner_name(source_stem)
    profile_label = PROFILE_LABELS.get(snapshot.profile, PROFILE_LABELS["general"])
    report_title = title or f"{owner}-{profile_label}技术面题库"
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    keywords = _join_short(snapshot.keywords, "暂无明显关键词")
    metrics = _join_short(snapshot.metrics, "暂无明显量化数据")
    topic_items = [block.topic for block in blocks[:8]]
    topics = "，".join(topic_items) if topic_items else "网络基础"

    lines = [
        f"# {report_title}",
        "",
        f"- 来源：{snapshot.source_name}",
        f"- 生成时间：{now}",
        f"- 识别方向：{profile_label}",
        f"- 关键词：{keywords}",
        f"- 量化线索：{metrics}",
        f"- 重点追问方向：{topics}",
        "",
        "## 简历摘要",
    ]

    summary = _section_summary(snapshot)
    lines.extend(summary or [f"- 未抽取到明显的项目/技能段落，以下题目按{profile_label}通用技术面生成。"])

    current_kind = ""
    question_index = 1
    for block in blocks:
        if block.kind != current_kind:
            current_kind = block.kind
            lines.extend(["", f"## {current_kind}"])
        lines.extend(
            [
                f"### Q{question_index}：{block.topic}",
                f"**简历依据**：{block.context}" if block.context else "**简历依据**：根据简历中识别到的相关技能或项目方向生成",
                f"**面试官问法**：{block.question}",
                "",
                "**参考答案要点**：",
                block.answer,
                "",
                "**继续追问**：",
            ]
        )
        for item in block.follow_ups[:3]:
            lines.append(f"- **{item}**")
            lines.append(f"  - 参考答案：{_follow_up_answer(item)}")
        lines.append("")
        question_index += 1

    lines.extend(
        [
            "## 使用建议",
            "- 优先背熟理论题的第一句话：定义、作用、场景。",
            "- 项目题不要只说做了什么，要能讲清楚为什么这样设计、怎么验证、出问题怎么排。",
            "- 练习时按“面试官问法”先口头回答，再对照“参考答案要点”补漏。",
        ]
    )
    return "\n".join(lines).strip() + "\n"


def resolve_output_path(
    source_name: str,
    output_dir: str | Path | None = None,
    output_name: str | None = None,
    profile: str = "general",
) -> Path:
    base_dir = Path(output_dir) if output_dir else _desktop_dir()
    base_dir.mkdir(parents=True, exist_ok=True)
    if output_name:
        if Path(output_name).name != output_name:
            raise ValueError("output_name must be a file name, not a path.")
        filename = output_name if output_name.lower().endswith(".md") else f"{output_name}.md"
    else:
        stem = Path(source_name).stem or "resume"
        owner = _nice_owner_name(stem)
        role = PROFILE_LABELS.get(profile, PROFILE_LABELS["general"])
        safe = re.sub(r"[^\w\u4e00-\u9fff.-]+", "-", f"{owner}-{role}技术面题库").strip("-._")
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        filename = f"{safe or '面试技术面题库'}-{timestamp}.md"
    return base_dir / filename


def _nice_owner_name(stem: str) -> str:
    cleaned = re.sub(r"(?i)resume|cv", "简历", stem)
    cleaned = re.split(r"[-_ ]?简历", cleaned, maxsplit=1)[0]
    cleaned = re.sub(r"[-_ ]?(网络|安全|前端|后端|Java|Python|测试|运维|售前)\d*$", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.strip("-_ .")
    return cleaned or stem.strip("-_ .") or "候选人"


def _desktop_dir() -> Path:
    home = Path.home()
    candidates = [
        home / "Desktop",
        home / "OneDrive" / "Desktop",
        Path(os.environ.get("USERPROFILE", str(home))) / "Desktop",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


def generate_markdown(
    resume_source: str | Path,
    *,
    title: str | None = None,
    question_count: int = 18,
    output_dir: str | Path | None = None,
    output_name: str | None = None,
) -> tuple[Path, str]:
    text, source_name = load_resume_text(resume_source)
    snapshot = parse_resume(text, source_name=source_name)
    markdown = build_report(snapshot, question_count=question_count, title=title)
    output_path = resolve_output_path(
        source_name,
        output_dir=output_dir,
        output_name=output_name,
        profile=snapshot.profile,
    )
    output_path.write_text(markdown, encoding="utf-8")
    return output_path, markdown
