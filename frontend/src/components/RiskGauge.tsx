import React from 'react';

export const RiskGauge = ({ score }: { score: number }) => {
  const color = score >= 70 ? 'text-red-500' : score >= 30 ? 'text-yellow-500' : 'text-green-500';
  const strokeDasharray = `${(score / 100) * 251.2} 251.2`; // 251.2 is roughly circumference of circle r=40

  return (
    <div className="relative flex justify-center items-center w-48 h-48">
      <svg className="w-full h-full transform -rotate-90" viewBox="0 0 100 100">
        <circle
          className="text-gray-200 stroke-current"
          strokeWidth="10" cx="50" cy="50" r="40" fill="transparent"
        ></circle>
        <circle
          className={`${color} stroke-current transition-all duration-1000 ease-out`}
          strokeWidth="10" strokeLinecap="round" cx="50" cy="50" r="40" fill="transparent"
          strokeDasharray={strokeDasharray}
        ></circle>
      </svg>
      <div className="absolute flex flex-col items-center">
        <span className={`text-4xl font-bold ${color}`}>{score}</span>
        <span className="text-sm text-gray-500">Risk Score</span>
      </div>
    </div>
  );
};