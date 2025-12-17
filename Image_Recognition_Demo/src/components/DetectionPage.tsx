import { useState } from 'react';
import { Upload, AlertCircle, CheckCircle, XCircle, Scan } from 'lucide-react';
import { motion, AnimatePresence } from 'motion/react';

interface DetectionResult {
  filename: string;
  dishName: string[];  // 改为数组，支持多个菜品
  basicInfo: string;
  problems: string[];
  qualityStatus: string;
  resultImage: string;
}

// API地址 - 使用5001端口避免与AirPlay冲突
const API_BASE_URL = 'http://localhost:5001';

export function DetectionPage() {
  const [uploadedImages, setUploadedImages] = useState<File[]>([]);
  const [isScanning, setIsScanning] = useState(false);
  const [results, setResults] = useState<DetectionResult[]>([]);
  const [showResults, setShowResults] = useState(false);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const files = Array.from(e.target.files);
      setUploadedImages(files);
      setShowResults(false);
      setResults([]);
    }
  };

  const handleStartDetection = async () => {
    if (uploadedImages.length === 0) {
      alert('请先上传图片');
      return;
    }

    setIsScanning(true);
    setShowResults(false);
    setResults([]);

    try {
      const detectionResults: DetectionResult[] = [];

      // 逐个处理每张图片
      for (const file of uploadedImages) {
        const formData = new FormData();
        formData.append('file', file);

        console.log('发送检测请求到:', `${API_BASE_URL}/api/detect`);
        const response = await fetch(`${API_BASE_URL}/api/detect`, {
          method: 'POST',
          body: formData,
        });

        console.log('API响应状态:', response.status, response.statusText);

        if (!response.ok) {
          const errorText = await response.text();
          console.error('API错误响应:', errorText);
          throw new Error(`检测失败: ${response.statusText}`);
        }

        const result = await response.json();
        console.log('API返回结果:', result);
        detectionResults.push(result);
      }

      // 确保至少显示1-3秒的检测动效
      const minDisplayTime = 1000; // 1秒
      const maxDisplayTime = 3000; // 3秒
      const displayTime = Math.min(Math.max(minDisplayTime, detectionResults.length * 500), maxDisplayTime);
      
      await new Promise(resolve => setTimeout(resolve, displayTime));

      setResults(detectionResults);
      setShowResults(true);
    } catch (error) {
      console.error('检测失败:', error);
      alert(`检测失败: ${error instanceof Error ? error.message : '未知错误'}`);
    } finally {
      setIsScanning(false);
    }
  };

  const getQualityLevel = (qualityStatus: string) => {
    // 如果qualityStatus为空字符串，返回null表示不显示质量判定
    if (!qualityStatus || qualityStatus === '') {
      return null;
    }
    if (qualityStatus === '合格') {
      return { text: '合格', color: 'text-green-600', bgColor: 'bg-green-50', icon: CheckCircle };
    } else if (qualityStatus === '轻微不合格') {
      return { text: '轻微不合格', color: 'text-yellow-600', bgColor: 'bg-yellow-50', icon: AlertCircle };
    } else if (qualityStatus === '一般不合格') {
      return { text: '一般不合格', color: 'text-orange-600', bgColor: 'bg-orange-50', icon: AlertCircle };
    } else {
      return { text: '严重不合格', color: 'text-red-600', bgColor: 'bg-red-50', icon: XCircle };
    }
  };

  return (
    <div>
      <div className="mb-8">
        <h1 className="mb-2">出餐口实时检测</h1>
        <p className="text-gray-500">上传菜品图片进行智能检测分析</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* 左侧：上传区域 */}
        <div className="space-y-6">
          <div className="bg-white rounded-lg p-8 shadow-sm">
            <h2 className="mb-6">上传图片</h2>
            
            <div className="space-y-4">
              <label className="block">
                <input
                  type="file"
                  multiple
                  accept="image/jpeg,image/png,image/jpg"
                  onChange={handleFileChange}
                  className="hidden"
                  id="file-upload"
                />
                <div className="border-2 border-dashed border-gray-300 rounded-lg p-12 text-center cursor-pointer hover:border-blue-500 transition-colors">
                  <Upload className="w-12 h-12 mx-auto mb-4 text-gray-400" />
                  <p className="text-gray-600 mb-2">点击上传图片</p>
                  <p className="text-gray-400 text-sm">支持 JPG、PNG 等格式</p>
                </div>
              </label>
            </div>

            {uploadedImages.length > 0 && (
              <div className="mt-6">
                <p className="text-gray-700 mb-3">已选择 {uploadedImages.length} 张图片：</p>
                <div className="space-y-2">
                  {uploadedImages.map((file, index) => (
                    <div key={index} className="flex items-center gap-3 p-3 bg-gray-50 rounded">
                      <img
                        src={URL.createObjectURL(file)}
                        alt={file.name}
                        className="w-16 h-16 object-cover rounded"
                      />
                      <span className="text-gray-600 text-sm truncate">{file.name}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <button
              onClick={handleStartDetection}
              disabled={uploadedImages.length === 0 || isScanning}
              className="w-full mt-6 px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
            >
              {isScanning ? '检测中...' : '开始检测'}
            </button>
          </div>
        </div>

        {/* 右侧：检测结果 */}
        <div>
          <AnimatePresence mode="wait">
            {isScanning ? (
              <motion.div
                key="scanning"
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.95 }}
                className="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-lg p-12 shadow-sm border border-blue-100 min-h-[500px] flex items-center justify-center"
              >
                <div className="text-center w-full">
                  {/* 主扫描环 */}
                  <div className="relative w-40 h-40 mx-auto mb-6">
                    {/* 外层脉冲环 */}
                    <motion.div
                      className="absolute inset-0 border-4 border-blue-200 rounded-full"
                      animate={{ 
                        scale: [1, 1.3, 1],
                        opacity: [0.5, 0, 0.5]
                      }}
                      transition={{ 
                        duration: 2,
                        repeat: Infinity,
                        ease: "easeInOut"
                      }}
                    />
                    
                    {/* 中层脉冲环 */}
                    <motion.div
                      className="absolute inset-0 border-4 border-blue-300 rounded-full"
                      animate={{ 
                        scale: [1, 1.2, 1],
                        opacity: [0.7, 0, 0.7]
                      }}
                      transition={{ 
                        duration: 2,
                        repeat: Infinity,
                        ease: "easeInOut",
                        delay: 0.3
                      }}
                    />

                    {/* 旋转扫描环 */}
                    <motion.div
                      className="absolute inset-0 border-4 border-blue-500 rounded-full"
                      animate={{ rotate: 360 }}
                      transition={{ 
                        duration: 1.5,
                        repeat: Infinity,
                        ease: "linear"
                      }}
                      style={{ 
                        borderTopColor: 'transparent',
                        borderLeftColor: 'transparent'
                      }}
                    />

                    {/* 反向旋转环 */}
                    <motion.div
                      className="absolute inset-2 border-4 border-indigo-400 rounded-full"
                      animate={{ rotate: -360 }}
                      transition={{ 
                        duration: 2,
                        repeat: Infinity,
                        ease: "linear"
                      }}
                      style={{ 
                        borderRightColor: 'transparent',
                        borderBottomColor: 'transparent'
                      }}
                    />

                    {/* 中心图标 */}
                    <div className="absolute inset-0 flex items-center justify-center">
                      <motion.div
                        animate={{ 
                          scale: [1, 1.1, 1],
                        }}
                        transition={{ 
                          duration: 1.5,
                          repeat: Infinity,
                          ease: "easeInOut"
                        }}
                      >
                        <Scan className="w-12 h-12 text-blue-600" />
                      </motion.div>
                    </div>

                    {/* 扫描粒子效果 */}
                    {[...Array(8)].map((_, i) => (
                      <motion.div
                        key={i}
                        className="absolute w-2 h-2 bg-blue-400 rounded-full"
                        style={{
                          left: '50%',
                          top: '50%',
                        }}
                        animate={{
                          x: [0, Math.cos((i * Math.PI) / 4) * 80],
                          y: [0, Math.sin((i * Math.PI) / 4) * 80],
                          opacity: [1, 0],
                          scale: [1, 0]
                        }}
                        transition={{
                          duration: 1.5,
                          repeat: Infinity,
                          delay: i * 0.15,
                          ease: "easeOut"
                        }}
                      />
                    ))}
                  </div>

                  {/* 文字信息 */}
                  <motion.div
                    animate={{ opacity: [0.5, 1, 0.5] }}
                    transition={{ duration: 2, repeat: Infinity }}
                  >
                    <p className="text-gray-700 mb-2 text-lg">正在扫描分析图片...</p>
                    <p className="text-gray-500 text-sm">AI 模型识别中</p>
                  </motion.div>

                  {/* 进度指示器 */}
                  <div className="mt-8 space-y-3">
                    {['图像预处理', '特征提取', '模型推理', '结果生成'].map((step, index) => (
                      <motion.div
                        key={step}
                        initial={{ opacity: 0, x: -20 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: index * 0.3 }}
                        className="flex items-center gap-3 text-sm text-gray-600"
                      >
                        <motion.div
                          className="w-2 h-2 bg-blue-500 rounded-full"
                          animate={{ scale: [1, 1.5, 1] }}
                          transition={{ 
                            duration: 1,
                            repeat: Infinity,
                            delay: index * 0.3
                          }}
                        />
                        {step}
                      </motion.div>
                    ))}
                  </div>
                </div>
              </motion.div>
            ) : showResults && results.length > 0 ? (
              <motion.div
                key="results"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                className="space-y-6"
              >
                {results.map((result, index) => {
                  const quality = getQualityLevel(result.qualityStatus);
                  const QualityIcon = quality?.icon;

                  return (
                    <motion.div
                      key={index}
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: index * 0.2 }}
                      className="bg-white rounded-lg p-6 shadow-sm"
                    >
                      <div className="flex items-center justify-between mb-4">
                        <h3>{result.filename}检测结果</h3>
                        {quality && QualityIcon && (
                          <motion.div
                            initial={{ scale: 0 }}
                            animate={{ scale: 1 }}
                            transition={{ delay: 0.3, type: "spring" }}
                            className={`flex items-center gap-2 px-4 py-2 rounded-full ${quality.bgColor}`}
                          >
                            <QualityIcon className={`w-5 h-5 ${quality.color}`} />
                            <span className={quality.color}>{quality.text}</span>
                          </motion.div>
                        )}
                      </div>

                      {/* 结果图片 */}
                      <div className="mb-6 rounded-lg overflow-hidden relative bg-gray-50 flex items-center justify-center min-h-[400px]">
                        <img
                          src={result.resultImage}
                          alt="检测结果"
                          className="w-full h-auto object-contain max-h-[70vh]"
                        />
                        <motion.div
                          initial={{ scaleX: 0 }}
                          animate={{ scaleX: 1 }}
                          transition={{ duration: 0.6, delay: 0.2 }}
                          className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-blue-500 to-indigo-500"
                          style={{ transformOrigin: 'left' }}
                        />
                      </div>

                      {/* 文字信息 */}
                      <div className="space-y-4">
                        <motion.div
                          initial={{ opacity: 0, x: -20 }}
                          animate={{ opacity: 1, x: 0 }}
                          transition={{ delay: 0.4 }}
                          className="border-l-4 border-blue-500 pl-4"
                        >
                          <p className="text-gray-500 text-sm mb-1">菜品种类</p>
                          <p className="text-gray-900 text-base">
                            {result.dishName.join('、')}
                          </p>
                        </motion.div>

                        {result.basicInfo && (
                          <motion.div
                            initial={{ opacity: 0, x: -20 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: 0.5 }}
                            className="border-l-4 border-green-500 pl-4"
                          >
                            <p className="text-gray-500 text-sm mb-1">基础信息</p>
                            <p className="text-gray-900 text-base">{result.basicInfo}</p>
                          </motion.div>
                        )}

                        {result.problems.length > 0 && (
                          <motion.div
                            initial={{ opacity: 0, x: -20 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: 0.6 }}
                            className="border-l-4 border-red-500 pl-4"
                          >
                            <p className="text-gray-500 text-sm mb-1">问题说明</p>
                            {result.problems[0] !== '无' ? (
                              <ul className="space-y-1">
                                {result.problems.map((problem, i) => (
                                  <motion.li
                                    key={i}
                                    initial={{ opacity: 0, x: -10 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    transition={{ delay: 0.7 + i * 0.1 }}
                                    className="text-gray-900 text-base"
                                  >
                                    {problem}
                                  </motion.li>
                                ))}
                              </ul>
                            ) : (
                              <p className="text-gray-900 text-base">无</p>
                            )}
                          </motion.div>
                        )}
                      </div>
                    </motion.div>
                  );
                })}
              </motion.div>
            ) : null}
          </AnimatePresence>
          
          {!showResults && !isScanning && (
            <div className="bg-white rounded-lg p-12 shadow-sm text-center">
              <div className="text-gray-400 mb-4">
                <AlertCircle className="w-16 h-16 mx-auto" />
              </div>
              <p className="text-gray-500">上传图片并开始检测后，结果将显示在这里</p>
            </div>
          )}
        
        {/* </div> 和 </div> 闭合的是更上层的 div */}
        </div> 
      </div>
    </div>
  );
}