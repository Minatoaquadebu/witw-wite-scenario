def apportion(stock, total):
    count = sum(stock.values())
    if any(n < 0 for n in stock.values()) or not 0 <= total <= count:
        raise ValueError('Invalid depot repair balance')
    if not count:
        return dict.fromkeys(stock, 0)
    shares = {k: n*total//count for k,n in stock.items()}
    priority = sorted(stock,key=lambda k:(-(stock[k]*total % count),k))
    for k in priority[:total-sum(shares.values())]:
        shares[k] += 1
    return shares
