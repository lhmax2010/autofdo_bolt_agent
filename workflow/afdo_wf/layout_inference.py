"""Block and position adjusted launch comparisons and design power."""
from collections import Counter, defaultdict
from functools import lru_cache
from math import exp, isfinite, lgamma, log, log1p, sqrt
from statistics import NormalDist, mean

from .common import require
from .stats import ibeta


def quantile(cdf, probability, upper=1.0):
    lower = 0.0
    for _ in range(64):
        middle = (lower + upper) / 2
        if cdf(middle) < probability:
            lower = middle
        else:
            upper = middle
    return (lower + upper) / 2


@lru_cache(maxsize=128)
def critical(df, alpha=0.05 / 6):
    require(df > 0 and 0 < alpha < 1, 'invalid t interval parameters')
    return quantile(lambda t: 1 - ibeta(df / 2, 0.5, df / (df + t*t)) / 2,
                    1 - alpha / 2, 100.0)


def interval(estimate, variance, df, alpha):
    se = sqrt(variance)
    half = critical(df, alpha) * se
    return dict(estimate=estimate, se=se, df=df, log_ci=[estimate-half, estimate+half])


def dot(left, right):
    return sum(a*b for a, b in zip(left, right, strict=True))


def cholesky(matrix):
    triangular = [[0.0]*len(matrix) for _ in matrix]
    for i, row in enumerate(matrix):
        for j in range(i+1):
            value = row[j] - dot(triangular[i][:j], triangular[j][:j])
            if i == j:
                require(value > 1e-10, 'arm and position design is not identifiable')
                triangular[i][j] = sqrt(value)
            else:
                triangular[i][j] = value / triangular[j][j]
    return triangular


def forward(triangular, target):
    solution = []
    for i, value in enumerate(target):
        solution.append((value-dot(triangular[i][:i], solution)) / triangular[i][i])
    return solution


class JointFit:
    """Fit categorical arm and position effects after removing each block's mean."""

    def __init__(self, blocks):
        require(bool(blocks), 'empty joint model')
        self.arms = sorted(arm for arm, _, _ in blocks[0])
        width = len(self.arms)
        require(width >= 2 and len(set(self.arms)) == width, 'invalid arm set')
        categories = sorted(position for _, position, _ in blocks[0])
        require(len(set(categories)) == width, 'invalid position set')
        rows = []
        for block in blocks:
            require(sorted(arm for arm, _, _ in block) == self.arms and
                    sorted(position for _, position, _ in block) == categories,
                    'incomplete joint-model block')
            require(all(isfinite(seconds) and seconds > 0 for _, _, seconds in block),
                    'invalid joint-model timing')
            logged = [log(seconds) for _, _, seconds in block]
            center = mean(logged)
            for (arm, position, _), outcome in zip(block, logged, strict=True):
                row = [float(arm == label) - 1/width for label in self.arms[1:]]
                row.extend(float(position == level) - 1/width for level in categories[1:])
                rows.append((row, outcome-center))
        fields = 2*(width-1)
        self.df = len(rows)-len(blocks)-fields
        require(self.df > 0, 'insufficient joint-model residual degrees of freedom')
        gram = [[sum(row[i]*row[j] for row, _ in rows) for j in range(fields)]
                for i in range(fields)]
        self.triangular = cholesky(gram)
        score = [sum(row[i]*y for row, y in rows) for i in range(fields)]
        self.rotated_score = forward(self.triangular, score)
        coefficients = [0.0]*fields
        for i in reversed(range(fields)):
            remainder = sum(self.triangular[j][i]*coefficients[j] for j in range(i+1, fields))
            coefficients[i] = (self.rotated_score[i]-remainder)/self.triangular[i][i]
        self.variance = sum((y-dot(row, coefficients))**2 for row, y in rows)/self.df
        self.positions = dict(zip(categories, [0.0, *coefficients[width-1:]], strict=True))

    def contrast(self, weights, alpha=0.05/6):
        require(set(weights) <= set(self.arms) and abs(sum(weights.values())) < 1e-12,
                'joint contrast weights must sum to zero over available arms')
        vector = [weights.get(arm, 0.0) for arm in self.arms[1:]] + [0.0]*(len(self.arms)-1)
        rotated = forward(self.triangular, vector)
        return interval(dot(rotated, self.rotated_score), self.variance*dot(rotated, rotated),
                        self.df, alpha)


def position_diagnostics(rows, alpha=0.05/6):
    """Equal-weight stratum means using paired log-time and position contrasts."""
    groups = defaultdict(list)
    for stratum, position_difference, log_ratio in rows:
        groups[stratum].append((position_difference, log_ratio))
    centers = {key: (mean(x for x, _ in data), mean(y for _, y in data))
               for key, data in groups.items()}
    position_mean = mean(x for x, _ in centers.values())
    estimate = mean(y for _, y in centers.values())
    residuals = [(x-centers[key][0], y-centers[key][1]) for key, x, y in rows]
    xx = sum(x*x for x, _ in residuals)
    require(xx > 0 and len(rows) > len(groups)+1, 'paired position model is not identifiable')
    xy = sum(x*y for x, y in residuals)
    slope = xy/xx
    unadjusted_df = len(rows)-len(groups)
    adjusted_df = unadjusted_df-1
    base = sum(1/len(data) for data in groups.values())/len(groups)**2
    extra = position_mean**2/xx
    unadjusted_variance = sum(y*y for _, y in residuals)/unadjusted_df
    adjusted_variance = sum((y-x*slope)**2 for x, y in residuals)/adjusted_df
    return dict(position_mean=mean(x for _, x, _ in rows), stratum_weighted_position_mean=position_mean,
                position_histogram=dict(sorted(Counter(x for _, x, _ in rows).items())),
                treatment_vif=(base+extra)/base, slope=slope,
                adjusted=interval(estimate-slope*position_mean, adjusted_variance*(base+extra),
                                  adjusted_df, alpha),
                unadjusted=interval(estimate, unadjusted_variance*base, unadjusted_df, alpha))


def launch_power(blocks, arms, paired_sd, alpha=0.05/6):
    """Integrate estimated residual variance for balanced, complete cycles."""
    df = (blocks-2)*(arms-1)
    require(df > 0 and paired_sd >= 0, 'invalid power inputs')
    if paired_sd == 0:
        return dict(superiority=1.0, equivalence=1.0, df=df)
    se = paired_sd/sqrt(blocks)
    cutoff = critical(df, alpha)
    normal = NormalDist()
    lower, upper, truth = log1p(-0.03), log1p(0.03), log1p(-0.05)
    step = (df+15*sqrt(2*df)+60)/2400
    gamma = df/2*log(2)+lgamma(df/2)
    superiority = equivalence = 0.0
    for index in range(2400):
        x = (index+0.5)*step
        probability = exp((df/2-1)*log(x)-x/2-gamma)*step
        half = cutoff*se*sqrt(x/df)
        superiority += probability*normal.cdf((lower-truth-half)/se)
        equivalence += probability*max(0, normal.cdf((upper-half)/se)-normal.cdf((lower+half)/se))
    return dict(superiority=min(1.0, superiority), equivalence=min(1.0, equivalence), df=df)
