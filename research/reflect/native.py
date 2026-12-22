import math
def value(name,n):
    if name=='distance':
        from scipy.spatial.distance import pdist
        import numpy as np
        return int(pdist(np.zeros((n,2))).size)
    if name=='tensor':
        from numpy.polynomial.polynomial import polyvander3d
        return int(polyvander3d([1],[2],[3],[n,n+1,n+2]).size)
    if name=='features':
        from sklearn.preprocessing import PolynomialFeatures
        import numpy as np
        return int(PolynomialFeatures(5).fit(np.zeros((1,n))).n_output_features_)
    if name=='negative':return math.factorial(n)
    raise ValueError(name)
