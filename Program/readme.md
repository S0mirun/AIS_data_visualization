# AIS-data-visualization

## レポジトリについて

三菱造船様，共和産業海運様との共同研究で提供いただいた，ある船の実際の航跡時系列データを整理，解析するためのレポジトリ
## 環境
| 言語・フレームワーク  | バージョン |
| --------------------- | ---------- |
| Python                | 3.9.5     |

## 内容
当レポジトリには，2023秋季講演会論文掲載用の内容や，CMA-ESの設定ファイル，postprocess等内容も含まれており，ファイルが多くなっている．<br>

ただし，解析のための重要なファイルは以下に列挙する数ファイルとそのimport内容のみ(ディレクトリ構造は省略)．

```
DXT.py
```
日本語や緯度経度の特殊なフォーマットが含まれた船長航跡の生データから，着桟など必要な部分を抜き出し，使いやすいフォーマットのcsvファイルに整理する．本レポジトリで最も重要なファイル．<br>
抽出や整理の具体的な分類方法やパラメータは，`DXT.py`の内容や，2023年度版の最終報告書を参照のこと．<br>
プログラムの内容について，以下のように出力モードを切り替えることができる．基本的には下図のように`CSV_SW`のみの使用が想定される，これは，指定した操船状況に相当する航跡データをcsvファイルに出力するモードである．<br>
`ALL_FILE_READ`がONの際は，対象ディレクトリ内の全ての生データを読み取る．パラメータや対象ファイルを変更する際はONにしておく必要があるが，読み取りに非常に時間がかかるので，出力モードの変更のみなどの場合はOFFにすると時短になる．
```
### switch the output mode
ALL_FILE_READ = 0 # read initial csv to get the target files 0:ON, 1:OFF
MOVIE_SW      = 1 # show movies of each day's selected OS    0:ON, 1:OFF
CSV_SW        = 0 # show csv files of eaac day's selected OS 0:0N, 1:OFF
TRAJ_SW       = 1 # plot trajectories of each day            0:0N, 1:OFF
OVERVIEW_SW   = 1 # plot all days' trajectory in a figure    0:ON, 1:OFF
```

```
guideline.py
```
`DXT.py`で整理した航跡情報から，速力低減ガイドラインを策定するファイル．詳細は2023年度版の最終報告書，2023年度秋季講演会論文を参照のこと．

```
ccplot.py
```
`DXT.py`で整理した航跡情報から，CMA-ESによる着桟航路求解時のcheck pointを策定するファイル．詳細は2023年度版の最終報告書，2023年度秋季講演会論文を参照のこと．

## 開発環境構築
環境構築にはdockerを用いている．
初めての際は以下のリンクを踏んで手順に従うとよい↓<br>

https://chigusa-web.com/blog/vs-code%E3%81%A7docker%E3%81%AEpython%E7%92%B0%E5%A2%83%E3%81%A7%E3%83%AA%E3%83%A2%E3%83%BC%E3%83%88%E9%96%8B%E7%99%BA/


VScodeを再起動した時は，左のリモートタブから開発コンテナを選択すると再接続可能↓<br>

https://qiita.com/ssugimoto/items/1cf6580df215405285b5

python3.7以下だとvscode上でのデバッグが難しい．バージョン指定するにはこの方法が良さそう↓<br>

https://qiita.com/ntatsuya/items/ef8f48d5e482d4b0f100

dockerを用いているが上記のリンク以外にも色々と方法があるので適した方法で環境構築すると良い(dockerである必要性も特にない)．<br>

ただし，dockerを用いる場合，**ubuntu OS経由でのpython**導入を推奨．具体的には，環境構築に用いるdockerfileの最初のFROM実行文が`FROM ubuntu:18.04`の様になっていれば良い．記事によっては`FROM:python`となっており，この場合OSがdebianになる（ことが多い）．
基本的な動作は変わらないが，論文作成時にベースとなるTimes new romanフォントの使用が難しくなるのでおすすめしない．<br>
一部の処理にfortranファイルをpythonモジュールに変換して用いており，そのために**f2py**ライブラリを使用している．<br>

## トラブルシューティング
### sudoが使えないとき
https://qiita.com/TK_bone/items/46542a2b94f86a7bc740


### Times new Romanが使えないとき
https://kenbo.hatenablog.com/entry/2018/11/28/111639
```
apt update
apt install sudo
sudo apt install msttcorefonts -qq
rm ~/.cache/matplotlib -rf
```

### f2pyを使ってgfortranを使用したいとき
```
apt install python3-dev
apt-get -y install gfortran
f2py -m  -c latlonconv.f90
```

### opencvを使いたいとき
```
apt install -y libopencv-dev
```

