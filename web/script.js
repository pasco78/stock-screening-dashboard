// 전역 데이터
let stockData = [
    { symbol: 'HSBC', return1y: 54.69, dividendYield: 5.06, score: 0.60 },
    { symbol: 'BCH', return1y: 19.35, dividendYield: 7.23, score: 0.56 },
    { symbol: 'TLK', return1y: 6.10, dividendYield: 6.66, score: 0.29 },
    { symbol: 'BSAC', return1y: 20.30, dividendYield: 5.50, score: 0.26 }
];

let originalData = [...stockData];
let scatterChart = null;
let barChart = null;

// 페이지 로드 시 초기화
document.addEventListener('DOMContentLoaded', function() {
    initializeCharts();
    updateTable();
    updateStats();
    setupEventListeners();
    updateTime();
});

// 이벤트 리스너 설정
function setupEventListeners() {
    // 가중치 슬라이더
    const weightReturn = document.getElementById('weight-return');
    const weightDividend = document.getElementById('weight-dividend');
    
    weightReturn.addEventListener('input', function() {
        const value = this.value;
        document.getElementById('weight-return-value').textContent = value + '%';
        document.getElementById('weight-dividend').value = 100 - value;
        document.getElementById('weight-dividend-value').textContent = (100 - value) + '%';
    });
    
    weightDividend.addEventListener('input', function() {
        const value = this.value;
        document.getElementById('weight-dividend-value').textContent = value + '%';
        document.getElementById('weight-return').value = 100 - value;
        document.getElementById('weight-return-value').textContent = (100 - value) + '%';
    });
    
    // 필터 적용 버튼
    document.getElementById('apply-filter').addEventListener('click', applyFilter);
}

// 필터 적용
function applyFilter() {
    const minReturn = parseFloat(document.getElementById('return-filter').value);
    const minDividend = parseFloat(document.getElementById('dividend-filter').value);
    const weightReturn = parseFloat(document.getElementById('weight-return').value) / 100;
    const weightDividend = parseFloat(document.getElementById('weight-dividend').value) / 100;
    
    // 데이터 필터링
    stockData = originalData.filter(stock => 
        stock.return1y >= minReturn && stock.dividendYield >= minDividend
    );
    
    // 점수 재계산
    if (stockData.length > 0) {
        recalculateScores(weightReturn, weightDividend);
    }
    
    // UI 업데이트
    updateTable();
    updateStats();
    updateCharts();
    
    // 애니메이션 효과
    animateUpdate();
}

// 점수 재계산
function recalculateScores(weightReturn, weightDividend) {
    // Min-Max 정규화
    const returns = stockData.map(s => s.return1y);
    const dividends = stockData.map(s => s.dividendYield);
    
    const minReturn = Math.min(...returns);
    const maxReturn = Math.max(...returns);
    const minDividend = Math.min(...dividends);
    const maxDividend = Math.max(...dividends);
    
    stockData.forEach(stock => {
        const normReturn = (maxReturn === minReturn) ? 0 : 
            (stock.return1y - minReturn) / (maxReturn - minReturn);
        const normDividend = (maxDividend === minDividend) ? 0 : 
            (stock.dividendYield - minDividend) / (maxDividend - minDividend);
        
        stock.score = weightReturn * normReturn + weightDividend * normDividend;
    });
    
    // 점수 기준 정렬
    stockData.sort((a, b) => b.score - a.score);
}

// 테이블 업데이트
function updateTable() {
    const tbody = document.getElementById('stock-tbody');
    tbody.innerHTML = '';
    
    if (stockData.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" style="text-align: center;">조건에 맞는 종목이 없습니다.</td></tr>';
        return;
    }
    
    stockData.forEach((stock, index) => {
        const row = document.createElement('tr');
        const rank = index + 1;
        const rankClass = rank <= 3 ? `rank-${rank}` : '';
        
        // 상태 배지 결정
        let badgeClass = 'badge-success';
        let badgeText = '우수';
        
        if (stock.score < 0.3) {
            badgeClass = 'badge-warning';
            badgeText = '보통';
        } else if (stock.score < 0.5) {
            badgeClass = 'badge-warning';
            badgeText = '양호';
        }
        
        row.innerHTML = `
            <td class="${rankClass}">${rank}</td>
            <td><strong>${stock.symbol}</strong></td>
            <td>${stock.return1y.toFixed(2)}%</td>
            <td>${stock.dividendYield.toFixed(2)}%</td>
            <td><strong>${stock.score.toFixed(2)}</strong></td>
            <td><span class="badge ${badgeClass}">${badgeText}</span></td>
        `;
        
        tbody.appendChild(row);
    });
}

// 통계 업데이트
function updateStats() {
    if (stockData.length === 0) {
        document.getElementById('best-return').textContent = '-';
        document.getElementById('best-dividend').textContent = '-';
        document.getElementById('avg-return').textContent = '-';
        document.getElementById('avg-dividend').textContent = '-';
        return;
    }
    
    // 최고 수익률
    const bestReturn = stockData.reduce((max, stock) => 
        stock.return1y > max.return1y ? stock : max, stockData[0]);
    document.getElementById('best-return').textContent = bestReturn.return1y.toFixed(2) + '%';
    document.querySelector('#best-return + .stat-label').textContent = bestReturn.symbol;
    
    // 최고 배당수익률
    const bestDividend = stockData.reduce((max, stock) => 
        stock.dividendYield > max.dividendYield ? stock : max, stockData[0]);
    document.getElementById('best-dividend').textContent = bestDividend.dividendYield.toFixed(2) + '%';
    document.querySelector('#best-dividend + .stat-label').textContent = bestDividend.symbol;
    
    // 평균 계산
    const avgReturn = stockData.reduce((sum, stock) => sum + stock.return1y, 0) / stockData.length;
    const avgDividend = stockData.reduce((sum, stock) => sum + stock.dividendYield, 0) / stockData.length;
    
    document.getElementById('avg-return').textContent = avgReturn.toFixed(2) + '%';
    document.getElementById('avg-dividend').textContent = avgDividend.toFixed(2) + '%';
    
    // AI 코멘트 업데이트
    updateAIComment();
}

// AI 코멘트 업데이트
function updateAIComment() {
    if (stockData.length === 0) {
        document.getElementById('ai-comment').textContent = 
            '현재 설정한 조건에 맞는 종목이 없습니다. 필터 조건을 완화해 보세요.';
        return;
    }
    
    const best = stockData[0];
    const weightReturn = document.getElementById('weight-return').value;
    const weightDividend = document.getElementById('weight-dividend').value;
    
    const comment = `이번 스크리닝에서는 ${stockData.length}개의 종목이 조건을 충족했습니다. ` +
        `가중치는 수익률 ${weightReturn}%, 배당 ${weightDividend}%를 적용했습니다. ` +
        `1위는 ${best.symbol}로, 1년 수익률 ${best.return1y.toFixed(2)}%, ` +
        `배당수익률 ${best.dividendYield.toFixed(2)}%로 종합 점수 ${best.score.toFixed(2)}점을 기록했습니다. ` +
        `상위 종목들은 안정적인 배당과 우수한 수익률을 동시에 보여주고 있습니다.`;
    
    document.getElementById('ai-comment').textContent = comment;
}

// 차트 초기화
function initializeCharts() {
    // Scatter Chart (수익률 vs 배당수익률)
    const scatterCtx = document.getElementById('scatterChart').getContext('2d');
    scatterChart = new Chart(scatterCtx, {
        type: 'scatter',
        data: {
            datasets: [{
                label: '종목 분포',
                data: stockData.map(stock => ({
                    x: stock.return1y,
                    y: stock.dividendYield,
                    label: stock.symbol
                })),
                backgroundColor: 'rgba(99, 102, 241, 0.6)',
                borderColor: 'rgba(99, 102, 241, 1)',
                borderWidth: 2,
                pointRadius: 8,
                pointHoverRadius: 10
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const index = context.dataIndex;
                            const stock = stockData[index];
                            return `${stock.symbol}: 수익률 ${stock.return1y.toFixed(2)}%, 배당 ${stock.dividendYield.toFixed(2)}%`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: '1년 수익률 (%)'
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: '배당수익률 (%)'
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                }
            }
        }
    });
    
    // Bar Chart (종목별 점수)
    const barCtx = document.getElementById('barChart').getContext('2d');
    barChart = new Chart(barCtx, {
        type: 'bar',
        data: {
            labels: stockData.map(stock => stock.symbol),
            datasets: [{
                label: '종합 점수',
                data: stockData.map(stock => stock.score),
                backgroundColor: [
                    'rgba(251, 191, 36, 0.8)',   // 금색
                    'rgba(156, 163, 175, 0.8)',  // 은색
                    'rgba(205, 127, 50, 0.8)',   // 동색
                    'rgba(99, 102, 241, 0.8)'    // 보라색
                ],
                borderColor: [
                    'rgba(251, 191, 36, 1)',
                    'rgba(156, 163, 175, 1)',
                    'rgba(205, 127, 50, 1)',
                    'rgba(99, 102, 241, 1)'
                ],
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 1,
                    title: {
                        display: true,
                        text: '점수'
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                x: {
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}

// 차트 업데이트
function updateCharts() {
    // Scatter Chart 업데이트
    scatterChart.data.datasets[0].data = stockData.map(stock => ({
        x: stock.return1y,
        y: stock.dividendYield,
        label: stock.symbol
    }));
    scatterChart.update();
    
    // Bar Chart 업데이트
    barChart.data.labels = stockData.map(stock => stock.symbol);
    barChart.data.datasets[0].data = stockData.map(stock => stock.score);
    barChart.update();
}

// 업데이트 애니메이션
function animateUpdate() {
    const dashboard = document.querySelector('.dashboard');
    dashboard.style.opacity = '0.8';
    setTimeout(() => {
        dashboard.style.opacity = '1';
    }, 300);
}

// 현재 시간 업데이트
function updateTime() {
    const now = new Date();
    const timeString = now.toLocaleString('ko-KR', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
    document.getElementById('update-time').textContent = timeString;
}

// CSV 데이터 로드 (옵션)
async function loadCSVData() {
    try {
        const response = await fetch('../data/screening_result.csv');
        const text = await response.text();
        const lines = text.split('\n');
        const headers = lines[0].split(',');
        
        const data = [];
        for (let i = 1; i < lines.length; i++) {
            if (lines[i].trim()) {
                const values = lines[i].split(',');
                const stock = {
                    symbol: values[0],
                    return1y: parseFloat(values[3]),
                    dividendYield: parseFloat(values[5]),
                    score: 0
                };
                data.push(stock);
            }
        }
        
        if (data.length > 0) {
            originalData = data;
            stockData = [...data];
            recalculateScores(0.6, 0.4);
            updateTable();
            updateStats();
            updateCharts();
        }
    } catch (error) {
        console.log('CSV 파일을 로드할 수 없습니다. 기본 데이터를 사용합니다.');
    }
}

// 페이지 로드 시 CSV 데이터 시도
loadCSVData();