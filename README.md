# cc-tools

競技プログラミング用の小さな CLI ツール集です。VS Code 拡張（[Fast Olympic Coding](https://github.com/celonymire/vscode-fastolympiccoding) や [Competitive Programming Helper](https://github.com/agrawal-d/cph)）でできることを、ターミナルだけで行います。

| コマンド | やること |
|---|---|
| `cc-listen` | ブラウザ拡張 [Competitive Companion](https://github.com/jmerle/competitive-companion) から問題を受け取り、サンプルを保存する |
| `cc-run` | コンパイルしてサンプルで判定する。インタラクティブ問題にも対応 |
| `cc-stress` | ランダムな入力で愚直解やジャッジと比べ、反例を探す |

### なぜ作ったか

AtCoder のログインに Cloudflare の確認が入るようになり、`oj login` や `acc login` のような、ツールが自分でログインする方式は通りにくくなりました。

`cc-listen` は、問題ページを **ログイン済みのブラウザ** に読んでもらい、その内容を受け取るだけです。ツールから AtCoder にはアクセスしないので、ログインも Cloudflare も関係ありません。

---

## 必要なもの

- Python 3.10 以上
- [online-judge-tools](https://github.com/online-judge-tools/oj)（`oj`）：`cc-run` が判定に使う。ログインは不要
- `g++` / `gcc`（C++ / C を使う場合）
- ブラウザ拡張 [Competitive Companion](https://github.com/jmerle/competitive-companion)
- 任意：GNU time（`/usr/bin/time`）。あるとメモリ使用量も判定する

Ubuntu（WSL2）で動作を確認しています。WSL2 では、Windows 側のブラウザから送られた問題もそのまま受け取れます。

## インストール

```bash
git clone https://github.com/wellover23/cc-tools.git
cd cc-tools
./install.sh
```

`install.sh` は `bin/` のコマンドを `~/.local/bin` にシンボリックリンクで置きます。置き場所は `PREFIX=/usr/local ./install.sh` のように変えられます。リンクなので、`git pull` すればそのまま更新されます。

online-judge-tools が入っていなければ、先に入れてください。

```bash
pipx install online-judge-tools
```

Competitive Companion 側の設定は要りません。`cc-listen` は、拡張機能がもともと送信先にしている 10045 番ポートで待ち受けます。

---

## いつもの流れ

```bash
# 1. 受信サーバを立てておく（ターミナルを 1 つ占有する）
cd ~/atcoder && cc-listen -t ~/template.cpp

# 2. ブラウザで問題（またはコンテストの「問題」タブ）を開き、Competitive Companion のボタンを押す
#    → ✔ abc300/a/  A - N-choice question  TL 2000ms  samples 3  +main.cpp

# 3. 別のターミナルで解いて判定する
cd ~/atcoder/abc300/a
cc-run

# 4. WA が取れないときは、反例を探す
cc-stress --init     # gen.py と naive.cpp の雛形ができる → 書き換える
cc-stress

# 5. 提出はブラウザから手で
```

---

## cc-listen

```bash
cc-listen [-r ROOT] [-t TEMPLATE] [-p PORT]
```

### 使い方

1. **起動しておく**：ターミナルで起動して、そのままにしておきます。問題を受け取るたびに、このターミナルに結果が表示されます。

   ```bash
   cd ~/atcoder && cc-listen
   ```

   ```
   listening on localhost:10045 → /home/you/atcoder  (Ctrl-C で終了)
   ```

2. **1 問だけ取る**：ブラウザで問題ページ（`…/contests/abc300/tasks/abc300_a`）を開き、Competitive Companion のアイコンを **左クリック** します。

   ```
   ✔ abc300/a/  A - N-choice question  TL 2000ms  samples 3  +main.cpp
   ```

   左から、保存先・問題名・制限時間・サンプルの数です。`+main.cpp` は、`-t` の雛形をコピーしたときだけ付きます。

3. **全問まとめて取る**：コンテストの「問題」タブ（URL が `…/contests/abc300/tasks` で終わる一覧ページ）でアイコンを押します。1 問ずつ届き、末尾に `(batch of 7)` のように全体の問題数が出ます。その数だけ `✔` が並んだら完了です。

4. **止める**：Ctrl-C を押します。`✔` が表示された時点で保存は終わっているので、止めてもファイルは消えません。次に問題を取るときに、もう一度起動します。

ボタンを押しても `cc-listen` が動いていなければ、何も起きません（エラーも出ません）。

### オプションと保存先

| オプション | 意味 | 既定 |
|---|---|---|
| `-r ROOT` | 保存先のルート | カレントディレクトリ |
| `-t FILE` | 新しい問題ディレクトリに `main.<拡張子>` としてコピーする雛形 | なし |
| `-p PORT` | 待ち受けるポート | 10045 |

- 同じ問題をもう一度送ると、**サンプル（`sample-*`）だけ** を上書きします。自分で足したケースや書きかけの `main.cpp` は消しません。
- `localhost` でのみ待ち受け、保存先のルートの外には書き込みません。

保存先のディレクトリ：

| サイト | 場所 | 例 |
|---|---|---|
| AtCoder | `<ROOT>/<コンテスト>/<問題記号>/` | `abc300/a/` |
| その他 | `<ROOT>/<サイト名>/<問題名>/` | `Codeforces/GCastleDefense/` |

---

## cc-run

```bash
cc-run [FILE] [-d] [-j JUDGE] [-- oj t に渡す引数...]
```

- `FILE` を省くと `main.*` を使います（`main.cpp` と `main.py` が両方あるときは指定が必要）。
- コンパイルするのは、ソースかフラグが変わったときだけです。2 回目以降はすぐ判定に入ります。
- 判定は `oj t` で行い、`test/` の `*.in` / `*.out` をすべて使います。制限時間とメモリ上限は `problem.json` から読みます（無ければ 2 秒）。

| 使い方 | 意味 |
|---|---|
| `cc-run` | `main.*` を判定する |
| `cc-run wa.cpp` | 別のファイルを判定する |
| `cc-run -d` | デバッグビルド（AddressSanitizer・UB sanitizer・`_GLIBCXX_DEBUG`）。配列外参照などで止まり、場所を表示する。制限時間は 5 倍に緩める |
| `cc-run -- -e 1e-6` | `--` 以降は `oj t` にそのまま渡る。この例は小数の誤差許容 |
| `cc-run -j judge.py` | インタラクティブ問題として判定する（後述） |

---

## cc-stress（通常の問題）

```bash
cc-stress [FILE] [-n NAIVE] [-g GEN] [-c COUNT] [--seed S] [-t TL] [-e EPS] [-d] [-j JUDGE] [--init] [--print SEED]
```

`gen.*` が作った入力で、`naive.*`（遅くても確実な解）と `FILE` を実行して答えを比べます。
食い違い・RE・TLE が出たらそこで止まり、入力と両者の出力を表示します。

```
WA seed 2  → test/stress-2.in / .out に保存
--- input
1
-8
--- expected (naive.py)
-8
--- actual (main.cpp)
0
```

- 見つかったケースは `test/stress-<seed>.in/.out` に保存されるので、直したあと `cc-run` でそのまま確かめられます。
- **生成器はシードを第 1 引数で受け取り**、それで乱数を初期化してください。同じシードなら同じ入力になり、反例を再現できます。Python なら、下の [ccgen](#ccgen入力生成ヘルパー) を import するだけで自動でそうなります。
- 要素数は小さく、値の範囲は問題の制約どおりにするのがおすすめです。反例を手で追いやすく、オーバーフローのような値が大きいときだけのバグも見つかります。
- 出力の比較では空白と改行の違いを無視します。小数は `-e 1e-6` で誤差を許します。

| オプション | 意味 | 既定 |
|---|---|---|
| `-n FILE` | 愚直解 | `naive.*` |
| `-g FILE` | 入力の生成器 | `gen.*` |
| `-c N` | 試す回数 | 1000 |
| `--seed S` | 最初のシード | 1 |
| `-t SEC` | `FILE` の制限時間（秒） | `problem.json`、無ければ 2 |
| `-e EPS` | 小数の許容誤差（相対・絶対の大きい方） | なし（完全一致） |
| `-d` | `FILE` をデバッグビルドで実行する | |
| `-j FILE` | インタラクティブ問題のジャッジ（後述） | `judge.*` |
| `--init` | `gen.py`（ccgen を使う雛形）と `naive.<拡張子>`（`FILE` のコピー）を作る。既にあるファイルは上書きしない | |
| `--print SEED` | 生成器がそのシードで作る入力を表示するだけ（比較はしない） | |

**ヒント**：`cc-stress -n main.cpp` のように `-n` に `FILE` 自身を渡すと、愚直解は実行せず、出力も比べずに **RE と TLE だけ** を探します。見つかった入力は `test/stress-<seed>.in` に保存します（期待出力が無いので `.out` は作りません。`cc-run` では正常終了すれば AC 扱いになります）。`cc-stress -n main.cpp -d` のように `-d` と組み合わせると、sanitizer が検出する配列外参照なども探せます。

---

## ccgen（入力生成ヘルパー）

一様乱数（`random.randint`）だけでは、`n = 1`・値が `10^9` ちょうど・全部同じ値・ソート済み・一直線の木、のような **WA の原因になりやすい入力がほとんど出ません**。
`ccgen` は、こうした入力を一定の割合で混ぜて出す Python のヘルパーです。`cc-stress` から実行される生成器は、何もしなくても `from ccgen import *` で読み込めます。

```python
from ccgen import *   # 第 1 引数のシードで乱数が初期化される

n = size(1, 8)
a = arr(n, 1, 10**9)
print(n)
print(*a)
```

たとえば「全要素が `10^9` のときだけ間違える」解答に対して、一様乱数の生成器では 1000 ケース回しても見つかりませんでしたが、この生成器では 36 ケース目に `n = 1, a = [1000000000]` を見つけました。

| 関数 | 返すもの | 混ぜる形 |
|---|---|---|
| `ri(lo, hi)` | `lo` 以上 `hi` 以下の整数 | 25% の確率で `lo`, `lo+1`, `hi-1`, `hi` のどれか。範囲が 0 をまたぐときは `-1`, `0`, `1` も混ぜる（符号ミスやゼロ除算向け） |
| `size(lo, hi)` | 要素数などの大きさ | `ri` よりさらに境界が出やすい（35%） |
| `arr(n, lo, hi)` | 整数の列 | ランダム、全部同じ、昇順、降順、2〜3 種類の値だけ、`lo`/`hi` だけ、`lo` と `hi` が交互 |
| `distinct(n, lo, hi)` | 互いに異なる整数の列 | ランダム、昇順、降順、`lo` と `hi` を必ず含む |
| `perm(n, base=1)` | 順列 | ランダム、恒等、逆順、1 回だけ交換、巡回シフト |
| `string(n, chars="ab")` | 文字列 | ランダム、1 種類の文字だけ、周期的、回文、ソート済み |
| `tree(n, base=1)` | 木の辺のリスト（`n-1` 本） | ランダム、パス、星型、毛虫型、二分木、深い木（頂点番号と辺の順はシャッフル） |
| `graph(n, m, base=1, connected=False)` | 単純無向グラフの辺のリスト | 自己ループ・多重辺なし。`connected=True` で連結 |
| `pick(a, b, ...)` / `chance(p)` / `shuffled(xs)` | 1 つ選ぶ / 確率 `p` で True / シャッフルしたコピー | |

- `arr` などは `shape="same"` のように形を指定することもできます（指定できる名前は `lib/ccgen.py` の各関数の説明を参照）。
- 標準の `random` と乱数の状態を共有しているので、`random.randint` などと混ぜて使えます。
- 生成器だけを手で動かして入力を見たいときは、`cc-stress --print 5` のようにシードを指定します。
- C++ などで生成器を書く場合は使えません（Python 専用）。

---

## インタラクティブ問題

`problem.json` がインタラクティブ問題になっているとき（`cc-listen` が自動で記録）か、`-j` を付けたときにこのモードになります。ジャッジは `judge.*` を自動で使います。

### ジャッジの書き方

- 第 1 引数で **秘密データのファイルのパス** を受け取る（数当てなら答えの値など）。
- 標準入出力で解答とやり取りする。**`print(..., flush=True)` を忘れずに。**
- 正解なら終了コード 0、不正解なら 0 以外で終わる。理由を stderr に書くと表示される（Python なら `sys.exit("理由")` で済む）。

`cc-stress --init` を実行すると、数当ての `judge.py` と、秘密データを作る `gen.py` の雛形ができます（既にあるファイルは上書きしません）。
この `judge.py` は秘密データのファイルを必須とするので、`cc-run` で使うときは `test/1.in` のように秘密データを置いてください。

### cc-run（ジャッジでの判定）

```bash
cc-run                 # judge.* を自動で使う
cc-run -j my_judge.py
```

- `test/*.in` を 1 つずつ、秘密データとしてジャッジに渡します。ただし **`sample-*` は使いません**。問題文の入出力例であって、ジャッジ用のデータではないからです。秘密データは `1.in` や `stress-*.in` のような名前で置いてください。
- 秘密データが 1 つも無ければ、ジャッジを引数なしで 1 回だけ実行します（ジャッジが自分で乱数を使う場合など）。

| 判定 | 条件 |
|---|---|
| AC | ジャッジが終了コード 0 で終わり、解答もその後 0.5 秒以内に終了コード 0 で終わった |
| WA | ジャッジが 0 以外で終わった（そのせいで入力が途切れた解答が後から異常終了しても WA） |
| RE | 解答がジャッジより先に異常終了した（またはジャッジは終了コード 0 なのに解答が異常終了した） |
| TLE | 制限時間の 2 倍（最低でも制限時間 + 2 秒）を過ぎても終わらない |
| TLE (終了しない) | ジャッジが終わったあと 0.5 秒以内に解答が終わらない |

失敗したケースでは、やり取りの最後の 20 行を表示します（`>` は解答→ジャッジ、`<` はジャッジ→解答）。

### cc-stress（インタラクティブ）

```bash
cc-stress --init                # gen.py と judge.py の雛形
cc-stress
cc-stress -j my_judge.py -c 500 # ジャッジを指定する（problem.json が無くてもこのモードになる）
```

`gen.py` がシードから秘密データを作り、それをジャッジに渡して判定します。愚直解は使いません。
失敗したら秘密データを `test/stress-<seed>.in` に保存し、やり取りを表示して止まります。

```
WA (judge exit 1) seed 4  17ms  → test/stress-4.in に保存
--- secret
2 2
--- やり取り（2 行。> 解答→ジャッジ、< ジャッジ→解答）
  < 2
  > ! 1
  --- judge stderr
不正解: 1（正解 2）
```

### flush について

C++ は `cin` を読む前に自動で `cout` を flush するので、`"\n"` だけでも普通は詰まりません。
詰まるのは、高速化のために `cin.tie(nullptr)` を書いたときです。その場合は `endl` か `cout << flush` を使ってください。
詰まると TLE になり、flush 忘れや入力待ちを確認するよう案内が表示されます。

---

## 問題ディレクトリの中身

```
abc300/a/
├── main.cpp          # -t で渡した雛形のコピー（既にあれば上書きしない）
├── problem.json      # URL・制限時間・メモリ上限・インタラクティブかどうか
├── test/
│   ├── sample-1.in   # cc-listen が保存（再取得で上書き）
│   ├── sample-1.out
│   ├── stress-2.in   # cc-stress が見つけた反例
│   └── stress-2.out
├── gen.py / naive.cpp / judge.py   # cc-stress --init で作るもの
└── .build/           # コンパイル結果（消しても次回作り直すだけ）
```

---

## コンパイルと設定

| 言語 | コマンド |
|---|---|
| C++（`.cpp` `.cc`） | `g++ -std=gnu++23 -O2 -g -Wall -Wextra -DLOCAL` |
| C（`.c`） | `gcc -O2 -g -Wall -Wextra -DLOCAL ... -lm`（`-std` は付けず、コンパイラの既定に任せる） |
| Python（`.py`） | `python3` |

`-DLOCAL` が付くので、`#ifdef LOCAL` でデバッグ出力を手元だけに出せます。

### AtCoder Library

[AtCoder Library](https://github.com/atcoder/ac-library) を使うときは、`atcoder/` フォルダを含むディレクトリを設定ファイルに書きます。

`~/.config/cc-tools/config.json`（`$XDG_CONFIG_HOME` があればその下）：

```json
{
  "acl_dir": "~/ac-library"
}
```

これで `-I~/ac-library` が付き、`#include <atcoder/all>` がそのまま使えます。環境変数 `ACL_DIR` でも指定でき、そちらが優先です。

### 環境変数

| 変数 | 意味 |
|---|---|
| `CXXFLAGS` / `CFLAGS` | C++ / C のフラグに追加する（例：`CXXFLAGS='-O0 -DMY_DEBUG' cc-run`） |
| `CXX` / `CC` | コンパイラを変える |
| `ACL_DIR` | AtCoder Library の場所（設定ファイルより優先） |
| `CC_PYPY=1` | Python を `pypy3` で実行する（`pypy3` が入っていれば。`0` や空なら無効） |

---

## 困ったとき

| 症状 | 対処 |
|---|---|
| `port 10045 を開けません` | 別の `cc-listen` が動いていないか確認する。または `-p` で変え、Competitive Companion の設定「Custom ports」にも同じ番号を足す |
| ボタンを押しても何も出ない | `cc-listen` が動いているか確認する。別のターミナルで動いている `cc-listen` が受け取っていることもある（`ss -ltnp \| grep 10045` で確認できる） |
| ブラウザに `Something went wrong while running Competitive Companion's AtCoderContestParser` | 問題ページをコンテスト用の処理で読もうとしている。アイコンの右クリックメニューの「Parse with …」は使わず、左クリックする。全問取るときは「問題」タブの一覧ページで押す |
| ブラウザに `… AtCoderProblemParser` のエラー | AtCoder のページを書き換える拡張機能やユーザースクリプト（AtCoder Easy Test v2 など）と衝突していることがある。一時的に止めて試す |
| `oj（online-judge-tools）が見つかりません` | `pipx install online-judge-tools` で入れる |
| `main.* が複数あります` | `cc-run main.cpp` のようにファイルを指定する |
| `test/*.in がありません` | `cc-listen` で取り直すか、`oj d URL` で取得する |
| `atcoder/all: No such file` | 上の「AtCoder Library」の設定をする |
| インタラクティブで TLE | 上の「flush について」を確認する |

---

## できないこと

- 提出（ブラウザから手で行う）
- C++ / C / Python 以外の言語（`bin/cc-run` の `build()` に実行方法を、`SOURCE_EXTS` に拡張子を足せば対応できる）
- 部分点の判定（インタラクティブはジャッジの終了コードによる AC / WA のみ）

## 開発

```bash
python3 -m unittest discover -s tests   # ccgen のテスト
```

## ライセンス

[MIT](LICENSE)
