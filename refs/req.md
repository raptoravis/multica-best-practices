# cicd

目标是QAbot来play，来提bug，Devbot来修复bug，Devbot不能修复的bugs才转交给人类。

QAbot只管提单，Devbot被分派去处理该issue。

团队中有多个成员，每个成员机器上有codex或者antigravtity或者grok或者claude或者omp等token额度受限的coding agent。QAbot和Devbot在成员的机器上运行。

使用multica，所有的成员都在一个团队workspace和project上工作。

multica自动化中通过派发bot去拉起对应机器上的QAbot去play、来提bug。

multica自动化中通过派发bot去拉起对应机器上的Devbot去处理issue。

但是派发bot使用谁的机器上的bot则需要根据谁的机器在空闲是否有token等来判断然后去派发。

Devbot去处理issue后还需要一个Verifybot去验收，验收通过后才提交推送合并，合并后如果有真实合并而不是fast forward则需要再次验收，验收通过该issue才能Done。

PR合并前Verifybot验收失败则Devbot继续修复。

PR合并后Verifybot验收失败则Devbot继续修复。

这个持续3轮还是失败则上报给人类。

纯multica原生方案，不需要“外部调度器与守护进程”。

需要把上述设计生成一个multica-team-workflow 的skill，每个成员使用该skill，就可以创建需要的bot。如果是admin模式则也创建分派的bot和配套的自动化。

---

test分支是人类的验收环境

需要能够部署指定的commit，作为验收环境

有防退化的test case

根据commit产生测试用例

部署失败直接启动修复，不能修复才通知人类

修复后，仍待 test 修复版复验，然后才能是Done，之前应该还是Review？

pgsql branching