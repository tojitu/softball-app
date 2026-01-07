import streamlit as st
import pandas as pd
from datetime import datetime
import os

# --- ファイル設定 ---
RECORD_FILE = "softball_full_records.csv"
PLAYER_MASTER = "players.csv"

def load_data(file, default_cols):
    if os.path.exists(file):
        try:
            return pd.read_csv(file, encoding='utf-8-sig')
        except:
            return pd.read_csv(file, encoding='cp932')
    return pd.DataFrame(columns=default_cols)

# --- 画面構成 ---
st.set_page_config(page_title="プロ仕様スタッツ管理", layout="wide")
st.title("🥎 プロ仕様 ソフトボール総合スタッツ分析")

players_df = load_data(PLAYER_MASTER, ["チーム名", "選手名", "背番号", "守備位置"])
df_all = load_data(RECORD_FILE, ["日時", "試合名", "チーム", "選手名", "タイプ", "結果", "進塁", "打点_自責", "対戦投手", "得点圏"])

# --- メニュー切り替え ---
menu = st.sidebar.radio("メニュー", ["スコア入力", "選手・チーム登録", "打者成績詳細", "投手成績詳細"])

# --- 1. 選手登録 ---
if menu == "選手・チーム登録":
    st.subheader("🆕 選手・チーム登録")
    with st.form("add_player"):
        t, n, no, pos = st.text_input("チーム名"), st.text_input("選手名"), st.text_input("背番号"), st.selectbox("守備位置", ["投手", "捕手", "内野手", "外野手"])
        if st.form_submit_button("登録"):
            new_p = pd.DataFrame([[t, n, no, pos]], columns=players_df.columns)
            pd.concat([players_df, new_p], ignore_index=True).to_csv(PLAYER_MASTER, index=False, encoding='utf-8-sig')
            st.success("登録完了"); st.rerun()

# --- 2. スコア入力 ---
elif menu == "スコア入力":
    st.sidebar.header("試合設定")
    game_name = st.sidebar.text_input("試合名", value="公式戦")
    all_teams = players_df["チーム名"].unique()
    bat_team = st.sidebar.selectbox("攻撃チーム", all_teams)
    pitch_team = st.sidebar.selectbox("守備チーム", [t for t in all_teams if t != bat_team] if len(all_teams)>1 else all_teams)
    
    sel_b = st.sidebar.selectbox("打者", players_df[players_df["チーム名"]==bat_team].apply(lambda x: f"{x['背番号']} {x['選手名']}", axis=1))
    sel_p = st.sidebar.selectbox("投手", players_df[players_df["チーム名"]==pitch_team].apply(lambda x: f"{x['背番号']} {x['選手名']}", axis=1))

    st.subheader(f"🏟️ 入力：{sel_b} vs {sel_p}")
    
    c1, c2, c3 = st.columns(3)
    with c1: is_risp = st.checkbox("得点圏（2塁または3塁に走者あり）")
    with c2: base = st.selectbox("最終進塁", ["アウト", "1塁", "2塁", "3塁", "本塁"])
    with c3: rbi = st.number_input("打点/自責点", 0, 4, 0)

    def save(t, res):
        new = pd.DataFrame({
            "日時": [datetime.now().strftime("%Y-%m-%d %H:%M")], "試合名": [game_name], "チーム": [bat_team],
            "選手名": [sel_b.split(" ")[1]], "タイプ": [t], "結果": [res], "進塁": [base], "打点_自責": [rbi],
            "対戦投手": [sel_p.split(" ")[1]], "得点圏": [1 if is_risp else 0]
        })
        pd.concat([df_all, new], ignore_index=True).to_csv(RECORD_FILE, index=False, encoding='utf-8-sig')
        st.success(f"{res} を記録！")

    t1, t2 = st.tabs(["打席", "走塁"])
    with t1:
        cols = st.columns(5)
        acts = ["単打", "二塁打", "三塁打", "本塁打", "四球", "三振", "ゴロ", "フライ", "犠飛", "死球"]
        for i, a in enumerate(acts):
            with cols[i%5]:
                if st.button(a, use_container_width=True): save("打席", a)
    with t2:
        if st.button("盗塁成功", use_container_width=True): save("走塁", "盗塁成功")

# --- 3. 打者成績詳細 ---
elif menu == "打者成績詳細":
    if df_all.empty: st.info("データがありません"); st.stop()
    
    st.subheader("📊 打者別 セイバーメトリクス・スタッツ")
    bat_df = df_all[df_all["タイプ"]=="打席"]
    run_df = df_all[df_all["タイプ"]=="走塁"]

    def calc_batter(g):
        name = g.name[1]
        pa = len(g)
        hits = g["結果"].isin(["単打", "二塁打", "三塁打", "本塁打"]).sum()
        ab = g["結果"].isin(["単打", "二塁打", "三塁打", "本塁打", "三振", "ゴロ", "フライ"]).sum()
        bb_hbp = g["結果"].isin(["四球", "死球"]).sum()
        so = (g["結果"]=="三振").sum()
        tb = (g["結果"]=="単打").sum() + (group_2b := (g["結果"]=="二塁打").sum())*2 + (group_3b := (g["結果"]=="三塁打").sum())*3 + (group_hr := (g["結果"]=="本塁打").sum())*4
        sf = (g["結果"]=="犠飛").sum()
        risp_hits = g[(g["得点圏"]==1) & (g["結果"].isin(["単打", "二塁打", "三塁打", "本塁打"]))].shape[0]
        risp_ab = g[(g["得点圏"]==1) & (g["結果"].isin(["単打", "二塁打", "三塁打", "本塁打", "三振", "ゴロ", "フライ"]))].shape[0]
        
        avg = hits/ab if ab>0 else 0
        obp = (hits+bb_hbp)/(ab+bb_hbp+sf) if (ab+bb_hbp+sf)>0 else 0
        slg = tb/ab if ab>0 else 0
        risp_avg = risp_hits/risp_ab if risp_ab>0 else 0
        
        return pd.Series({
            "打率": f"{avg:.3f}", "試合": g["試合名"].nunique(), "打席": pa, "打数": ab, "安打": hits,
            "打点": g["打点_自責"].sum(), "本塁打": group_hr, "盗塁": (run_df[run_df["選手名"]==name]["結果"]=="盗塁成功").sum(),
            "得点圏打率": f"{risp_avg:.3f}", "出塁率": f"{obp:.3f}", "長打率": f"{slg:.3f}", "OPS": f"{obp+slg:.3f}",
            "三振率": f"{so/pa:.2f}" if pa>0 else "0.00", "BB/K": f"{bb_hbp/so:.2f}" if so>0 else "∞"
        })

    st.dataframe(bat_df.groupby(["チーム", "選手名"]).apply(calc_batter), use_container_width=True)

# --- 4. 投手成績詳細 ---
elif menu == "投手成績詳細":
    if df_all.empty: st.info("データがありません"); st.stop()
    st.subheader("📊 投手別 詳細スタッツ")
    
    p_df = df_all[df_all["タイプ"]=="打席"].groupby("対戦投手").agg({
        "結果": [
            lambda x: x.isin(["単打", "二塁打", "三塁打", "本塁打"]).sum(), # H
            lambda x: (x=="三振").sum(), # K
            lambda x: (x=="四球").sum(), # BB
            lambda x: (x=="本塁打").sum(), # HR
            "count" # TBF
        ],
        "打点_自責": "sum"
    })
    p_df.columns = ["被安打", "奪三振", "与四球", "被本塁打", "対戦打者", "自責点"]
    # 簡易防御率計算（1試合7イニング想定）
    # ※正確なイニング入力がないため、アウト数/3での計算への拡張も可能
    st.dataframe(p_stats := p_df.assign(K9=lambda x: (x["奪三振"]*7 / (x["対戦打者"]/4)).map("{:.2f}".format)), use_container_width=True)