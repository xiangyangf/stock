import akshare as ak
import pandas as pd
import datetime
from datetime import timedelta
from datetime import date
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
_logger = logging.getLogger(__name__)
file_handler = logging.FileHandler("app.log")
formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
file_handler.setFormatter(formatter)
_logger.addHandler(file_handler)

def get_limit_up_stocks():
    """获取当日涨停股票"""
    try:
        # 获取A股股票列表
        stock_list = ak.stock_zh_a_spot_em()
        print(f"获取到{len(stock_list)}只A股股票")
        
        # 筛选涨停股票（涨跌幅 >= 9.8% 近似认为涨停）
        # 实际涨停价计算更复杂，这里简化处理
        limit_up_stocks = stock_list[stock_list['涨跌幅'] >= 9.8]
        print(f"当日涨停股票共{len(limit_up_stocks)}只")
        
        return limit_up_stocks
    except Exception as e:
        print(f"获取涨停股票失败: {e}")
        return pd.DataFrame()

def calculate_indicator(stock_code):
    try:
        # 获取今日数据
        formatted_date = date.today().strftime("%Y%m%d")

        print(f"today date: {formatted_date}")
        today_data = ak.stock_zh_a_daily(symbol=stock_code, start_date=formatted_date, end_date=formatted_date)
        print(f"today data: {today_data}")
        if today_data.empty:
            return None
        
        # 今日涨停价（收盘价）
        today_price = today_data.iloc[0]['收盘']
        
        print(f"stock code: {stock_code}, 涨停价: {today_price}")
        # 今日成交额（万元转换为元）
        today_turnover = today_data.iloc[0]['成交额'] * 10000
        
        print(f"今日成交额(元): {today_turnover}")
        # 获取近三年数据
        three_years_ago = datetime.date.today() - timedelta(days=3*365)
        history_data = ak.stock_zh_a_daily(symbol=stock_code, start_date=str(three_years_ago), end_date=str(datetime.date.today()))
        
        if history_data.empty:
            return None
        
        # 近三年最低价
        three_year_low = history_data['最低'].min()
        
        print(f"三年最低价: {three_year_low}")
        # 获取自由流通市值（亿转换为元）
        stock_info = ak.stock_individual_info_em(symbol=stock_code)
        circ_cap = None
        for _, row in stock_info.iterrows():
            if '自由流通市值' in row['item']:
                circ_cap = float(row['value'].replace('亿', '')) * 100000000
                break
        
        if circ_cap is None:
            print(f"无法获取{stock_code}的自由流通市值")
            return None
        
        print(f"自由流通市值(元): {circ_cap}")
        # 计算指标
        indicator = (three_year_low / today_price) * circ_cap
        #_logger.info(f"stock code: {stock_code}, 涨停价: {today_price}, 三年最低价: {three_year_low}, 自由流通市值(元): {circ_cap}, 今日成交额(元): {today_turnover},计算指标值: {indicator}")
        print(f"stock code: {stock_code}, 涨停价: {today_price}, 三年最低价: {three_year_low}, 自由流通市值(元): {circ_cap}, 今日成交额(元): {today_turnover},计算指标值: {indicator}")
        return {
            '股票代码': stock_code,
            '今日涨停价': today_price,
            '三年最低价': three_year_low,
            '自由流通市值(元)': circ_cap,
            '今日成交额(元)': today_turnover,
            '计算指标值': indicator,
            '是否符合条件': indicator > today_turnover
        }
    except Exception as e:
        print(f"计算{stock_code}指标失败: {e}")
        return None

def filter_stocks():
    """筛选符合条件的股票"""
    # 获取涨停股票
    limit_up_stocks = get_limit_up_stocks()
    if limit_up_stocks.empty:
        print("没有找到涨停股票")
        return
    
    result = []
    
    # 遍历涨停股票并计算指标
    for _, row in limit_up_stocks.iterrows():
        stock_code = row['代码']
        stock_name = row['名称']
        print(f"正在处理: {stock_code} {stock_name}")
        
        indicator_data = calculate_indicator(stock_code)
        if indicator_data:
            indicator_data['股票名称'] = stock_name
            result.append(indicator_data)
    
    # 转换为DataFrame并筛选符合条件的股票
    result_df = pd.DataFrame(result)
    if not result_df.empty:
        qualified_stocks = result_df[result_df['是否符合条件'] == True]
        print(f"\n符合条件的股票共{len(qualified_stocks)}只:")
        print(qualified_stocks[['股票代码', '股票名称', '今日涨停价', '三年最低价', '计算指标值', '今日成交额(元)']])
        
        # 保存结果到CSV
        qualified_stocks.to_csv('qualified_stocks.csv', index=False, encoding='utf-8-sig')
        print("\n结果已保存到qualified_stocks.csv")
    else:
        print("没有计算出有效结果")

if __name__ == "__main__":
    # 设置中文显示
    pd.set_option('display.unicode.east_asian_width', True)
    pd.set_option('display.max_columns', None)
    
    print("开始筛选符合条件的股票...")
    filter_stocks()
    print("筛选完成")
